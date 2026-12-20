from __future__ import annotations

import httpx
import pytest

from app.providers.mock import DeterministicMockProvider
from app.providers.openai_compatible import OpenAICompatibleProvider


def make_provider(monkeypatch: pytest.MonkeyPatch, handler):
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "llm_base_url", "http://runtime:8000/v1")
    monkeypatch.setattr(openai_compatible.settings, "llm_model", "model-a")
    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "llama.cpp")

    class Client(httpx.AsyncClient):
        def __init__(self, *args, **kwargs):
            kwargs["transport"] = httpx.MockTransport(handler)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(openai_compatible.httpx, "AsyncClient", Client)
    return OpenAICompatibleProvider()


@pytest.mark.asyncio
async def test_mock_is_available_but_never_reports_a_loaded_model():
    status = await DeterministicMockProvider().health_status()

    assert status.provider_available is True
    assert status.inference_service_available is False
    assert status.model_loaded is False
    assert status.ready is False
    assert status.demo is True
    assert status.error_code == "demo_mode"


@pytest.mark.asyncio
async def test_local_status_reports_exact_configured_model_identity(monkeypatch):
    async def handler(request):
        assert request.url.path == "/v1/models"
        return httpx.Response(200, json={"data": [{"id": "model-a"}, {"id": "model-b"}]})

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.inference_service_available is True
    assert status.model_loaded is True
    assert status.configured_model == "model-a"
    assert status.actual_model == "model-a"
    assert status.available_models == ["model-a", "model-b"]
    assert status.ready is True


@pytest.mark.asyncio
async def test_configured_model_after_catalog_preview_limit_is_still_detected(monkeypatch):
    async def handler(request):
        entries = [{"id": f"model-{index:02}"} for index in range(40)]
        entries.append({"id": "model-z"})
        return httpx.Response(200, json={"data": entries})

    provider = make_provider(monkeypatch, handler)
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "llm_model", "model-z")
    status = await provider.health_status()

    assert status.model_loaded is True
    assert status.actual_model == "model-z"
    assert "model-z" in status.available_models
    assert len(status.available_models) == 32


@pytest.mark.asyncio
async def test_local_service_up_but_configured_model_missing_is_not_ready(monkeypatch):
    async def handler(request):
        return httpx.Response(200, json={"data": [{"id": "other-model"}]})

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.inference_service_available is True
    assert status.model_loaded is False
    assert status.actual_model == "other-model"
    assert status.ready is False
    assert status.error_code == "configured_model_not_loaded"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("response", "error_code", "service_available"),
    [
        (httpx.Response(401), "inference_auth_failed", True),
        (httpx.Response(404), "inference_endpoint_not_found", False),
        (httpx.Response(429), "inference_rate_limited", True),
        (httpx.Response(503), "inference_upstream_error", False),
        (httpx.Response(200, json={"unexpected": []}), "inference_protocol_error", True),
    ],
)
async def test_local_health_failures_are_normalized(
    monkeypatch, response, error_code, service_available
):
    async def handler(request):
        return response

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.provider_available is False
    assert status.inference_service_available is service_available
    assert status.model_loaded is False
    assert status.error_code == error_code
    assert status.message
    assert "runtime:8000" not in status.message


@pytest.mark.asyncio
async def test_local_transport_failure_is_normalized(monkeypatch):
    async def handler(request):
        raise httpx.ConnectError("private transport detail", request=request)

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.inference_service_available is False
    assert status.error_code == "inference_unavailable"
    assert status.message == "The configured local inference service could not be reached."


def test_provider_errors_have_stable_public_shape():
    from app.providers.openai_compatible import ProviderUnavailableError

    error = ProviderUnavailableError("The local inference service is unavailable.")

    assert error.as_dict() == {
        "code": "inference_unavailable",
        "message": "The local inference service is unavailable.",
    }


def test_metric_backend_labels_are_canonical_and_bounded():
    from app.providers.metrics import normalize_backend

    assert normalize_backend("LLAMA_CPP") == "llama.cpp"
    assert normalize_backend(" deterministic-mock ") == "mock"
    assert normalize_backend("custom-user-backend") == "unknown"


@pytest.mark.asyncio
async def test_model_status_routes_expose_loaded_identity_without_runtime_url(monkeypatch):
    from app.providers.base import ProviderHealth
    from app.routers import models

    class FakeProvider:
        async def health_status(self):
            return ProviderHealth(
                mode="local",
                backend="llama.cpp",
                provider_available=True,
                inference_service_available=True,
                model_loaded=True,
                configured_model="model-a",
                actual_model="model-a",
                available_models=["model-a"],
            )

    monkeypatch.setattr(models, "get_chat_provider", lambda: FakeProvider())

    active = await models.active_model()
    ready = await models.model_readiness()

    assert active["ready"] is True
    assert active["model_loaded"] is True
    assert active["actual_model"] == "model-a"
    assert active["deployment"] == "self-hosted"
    assert "base_url" not in active
    assert ready["inference_service_available"] is True
    assert ready["configured_model"] == "model-a"
    assert ready["actual_model"] == "model-a"

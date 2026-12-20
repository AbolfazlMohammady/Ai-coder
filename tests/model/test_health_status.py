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
    assert status.inference_service_healthy is False
    assert status.model_catalog_match is False
    assert status.model_load_state == "not_loaded"
    assert status.model_loaded is False
    assert status.ready is False
    assert status.demo is True
    assert status.error_code == "demo_mode"
    assert status.capabilities.text_streaming is False


@pytest.mark.asyncio
async def test_local_status_reports_exact_configured_model_identity(monkeypatch):
    async def handler(request):
        if request.url.path == "/v1/models":
            return httpx.Response(
                200, json={"data": [{"id": "model-a"}, {"id": "model-b"}]}
            )
        if request.url.path == "/health":
            return httpx.Response(200)
        return httpx.Response(404)

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.provider_available is True
    assert status.inference_service_available is True
    assert status.inference_service_healthy is True
    assert status.model_catalog_match is True
    assert status.model_load_state == "loaded"
    assert status.model_loaded is True
    assert status.configured_model == "model-a"
    assert status.actual_model == "model-a"
    assert status.available_models == ["model-a", "model-b"]
    assert status.ready is True
    assert status.capabilities.text_streaming is True
    assert status.capabilities.cooperative_cancellation is True
    assert status.capabilities.tool_calls is False
    assert status.capabilities.vision is False
    assert status.capabilities.embeddings is False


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

    assert status.inference_service_healthy is True
    assert status.model_catalog_match is True
    assert status.model_loaded is True
    assert status.actual_model == "model-z"
    assert "model-z" in status.available_models
    assert len(status.available_models) == 32


@pytest.mark.asyncio
async def test_catalog_match_without_healthy_runtime_is_not_ready(monkeypatch):
    async def handler(request):
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "model-a"}]})
        if request.url.path == "/health":
            return httpx.Response(503)
        return httpx.Response(404)

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.provider_available is True
    assert status.inference_service_available is True
    assert status.inference_service_healthy is False
    assert status.model_catalog_match is True
    assert status.model_load_state == "not_loaded"
    assert status.model_loaded is False
    assert status.ready is False
    assert status.error_code == "model_not_loaded"


@pytest.mark.asyncio
async def test_runtime_model_catalog_paths_are_not_exposed_as_model_ids(monkeypatch):
    async def handler(request):
        if request.url.path == "/v1/models":
            return httpx.Response(
                200, json={"data": [{"id": "/models/private/model.gguf"}]}
            )
        return httpx.Response(200)

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.model_catalog_match is False
    assert status.actual_model is None
    assert status.available_models == []


@pytest.mark.asyncio
async def test_local_service_up_but_configured_model_missing_is_not_ready(monkeypatch):
    async def handler(request):
        return httpx.Response(200, json={"data": [{"id": "other-model"}]})

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.provider_available is True
    assert status.inference_service_available is True
    assert status.inference_service_healthy is True
    assert status.model_catalog_match is False
    assert status.model_load_state == "not_loaded"
    assert status.model_loaded is False
    assert status.actual_model == "other-model"
    assert status.ready is False
    assert status.error_code == "configured_model_not_loaded"


@pytest.mark.asyncio
async def test_generic_openai_compatible_catalog_is_not_misreported_as_loaded(monkeypatch):
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "openai-compatible")

    async def handler(request):
        return httpx.Response(200, json={"data": [{"id": "model-a"}]})

    make_provider(monkeypatch, handler)
    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "openai-compatible")
    status = await OpenAICompatibleProvider().health_status()

    assert status.inference_service_healthy is True
    assert status.model_catalog_match is True
    assert status.model_load_state == "unknown"
    assert status.model_loaded is False
    assert status.ready is False
    assert status.error_code == "model_load_state_unknown"


@pytest.mark.asyncio
async def test_ollama_loaded_state_uses_native_process_catalog(monkeypatch):
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "llm_base_url", "http://ollama:11434/v1")
    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "ollama")

    async def handler(request):
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "model-a"}]})
        if request.url.path == "/api/ps":
            return httpx.Response(200, json={"models": [{"name": "model-a"}]})
        return httpx.Response(404)

    make_provider(monkeypatch, handler)
    monkeypatch.setattr(openai_compatible.settings, "llm_base_url", "http://ollama:11434/v1")
    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "ollama")
    status = await OpenAICompatibleProvider().health_status()

    assert status.model_catalog_match is True
    assert status.model_load_state == "loaded"
    assert status.model_loaded is True
    assert status.ready is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("response", "error_code", "service_available"),
    [
        (httpx.Response(401), "inference_auth_failed", True),
        (httpx.Response(404), "inference_endpoint_not_found", True),
        (httpx.Response(429), "inference_rate_limited", True),
        (httpx.Response(503), "inference_upstream_error", True),
        (httpx.Response(200, json={"unexpected": []}), "inference_protocol_error", True),
    ],
)
async def test_local_health_failures_are_normalized(
    monkeypatch, response, error_code, service_available
):
    async def handler(request):
        return response

    status = await make_provider(monkeypatch, handler).health_status()

    # Adapter selection is independent of whether the runtime can serve requests.
    assert status.provider_available is True
    assert status.inference_service_available is service_available
    assert status.inference_service_healthy is False
    assert status.model_loaded is False
    assert status.error_code == error_code
    assert status.message
    assert "runtime:8000" not in status.message


@pytest.mark.asyncio
async def test_health_reports_runtime_reachability_separately_from_adapter_selection(monkeypatch):
    async def handler(request):
        raise httpx.ConnectError("private transport detail", request=request)

    provider = make_provider(monkeypatch, handler)
    assert await provider.health() is False

    status = await provider.health_status()
    assert status.provider_available is True
    assert status.inference_service_available is False


@pytest.mark.asyncio
async def test_local_transport_failure_is_normalized(monkeypatch):
    async def handler(request):
        raise httpx.ConnectError("private transport detail", request=request)

    status = await make_provider(monkeypatch, handler).health_status()

    assert status.provider_available is True
    assert status.inference_service_available is False
    assert status.inference_service_healthy is False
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
async def test_model_status_routes_expose_load_and_capability_evidence(monkeypatch):
    from app.providers.base import ProviderCapabilities, ProviderHealth
    from app.routers import models

    class FakeProvider:
        async def health_status(self):
            return ProviderHealth(
                mode="local",
                backend="llama.cpp",
                provider_available=True,
                inference_service_available=True,
                inference_service_healthy=True,
                model_catalog_match=True,
                model_load_state="loaded",
                model_loaded=True,
                configured_model="model-a",
                actual_model="model-a",
                available_models=["model-a"],
                capabilities=ProviderCapabilities(text_streaming=True),
            )

        async def generation_smoke_test(self):
            return {"verified": True, "model_id": "model-a"}

    monkeypatch.setattr(models, "get_chat_provider", lambda: FakeProvider())
    monkeypatch.setattr(models.settings, "environment", "development")

    active = await models.active_model()
    ready = await models.model_readiness()
    smoke = await models.generation_check()

    assert active["ready"] is True
    assert active["model_catalog_match"] is True
    assert active["model_load_state"] == "loaded"
    assert active["actual_model"] == "model-a"
    assert active["deployment"] == "self-hosted"
    assert active["healthy"] is True
    assert active["label"] == "LOCAL MODEL READY"
    assert "base_url" not in active
    assert "available_models" not in active
    assert ready["inference_service_available"] is True
    assert ready["inference_service_healthy"] is True
    assert ready["configured_model"] == "model-a"
    assert ready["actual_model"] == "model-a"
    assert ready["capabilities"]["text_streaming"] is True
    assert smoke["verified"] is True


@pytest.mark.asyncio
async def test_active_model_does_not_call_offline_runtime_healthy(monkeypatch):
    from app.providers.base import ProviderHealth
    from app.routers import models

    class OfflineProvider:
        async def health_status(self):
            return ProviderHealth(
                mode="local",
                backend="llama.cpp",
                provider_available=True,
                inference_service_available=False,
                inference_service_healthy=False,
                model_catalog_match=False,
                model_load_state="unknown",
                model_loaded=False,
                configured_model="model-a",
            )

    monkeypatch.setattr(models, "get_chat_provider", lambda: OfflineProvider())

    active = await models.active_model()

    assert active["provider_available"] is True
    assert active["inference_service_available"] is False
    assert active["inference_service_healthy"] is False
    assert active["healthy"] is False
    assert active["ready"] is False
    assert active["label"] == "LOCAL INFERENCE — NOT READY"


@pytest.mark.asyncio
async def test_generation_check_is_hidden_outside_local_development(monkeypatch):
    from fastapi import HTTPException
    from app.routers import models

    monkeypatch.setattr(models.settings, "environment", "production")

    with pytest.raises(HTTPException) as error:
        await models.generation_check()

    assert error.value.status_code == 404

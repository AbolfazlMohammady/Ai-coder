from __future__ import annotations

import asyncio

import httpx
import pytest

from app.providers.base import GenerationOptions
from app.providers.openai_compatible import (
    OpenAICompatibleProvider,
    ProviderProtocolError,
    ProviderTimeoutError,
    ProviderUnavailableError,
)


def make_provider(monkeypatch: pytest.MonkeyPatch, handler):
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "llm_base_url", "http://runtime:8000/v1")
    monkeypatch.setattr(openai_compatible.settings, "llm_model", "small-local-test")
    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "openai-compatible")
    monkeypatch.setattr(openai_compatible.settings, "llm_api_key", "local-test-token")
    monkeypatch.setattr(openai_compatible.settings, "llm_timeout_seconds", 2.0)
    monkeypatch.setattr(openai_compatible.settings, "llm_connect_timeout_seconds", 0.2)
    monkeypatch.setattr(openai_compatible.settings, "llm_read_timeout_seconds", 1.0)
    monkeypatch.setattr(openai_compatible.settings, "llm_max_concurrency", 1)

    class Client(httpx.AsyncClient):
        def __init__(self, *args, **kwargs):
            kwargs["transport"] = httpx.MockTransport(handler)
            super().__init__(*args, **kwargs)

    monkeypatch.setattr(openai_compatible.httpx, "AsyncClient", Client)
    return OpenAICompatibleProvider()


@pytest.mark.asyncio
async def test_health_reports_provider_availability_separately_from_model_readiness(monkeypatch):
    async def handler(request):
        return httpx.Response(200, json={"data": [{"id": "small-local-test"}]})

    provider = make_provider(monkeypatch, handler)
    assert await provider.health() is True
    status = await provider.health_status()
    assert status.provider_available is True
    assert status.model_catalog_match is True
    assert status.model_load_state == "unknown"
    assert status.model_loaded is False
    assert status.ready is False


@pytest.mark.asyncio
async def test_stream_yields_incremental_sse_content(monkeypatch):
    body = (
        'data: {"choices":[{"delta":{"content":"hello "}}]}\n\n'
        'data: {"choices":[{"delta":{"content":"world"}}]}\n\n'
        "data: [DONE]\n\n"
    )

    async def handler(request):
        assert request.url.path == "/v1/chat/completions"
        assert request.headers["authorization"] == "Bearer local-test-token"
        return httpx.Response(200, text=body, headers={"content-type": "text/event-stream"})

    provider = make_provider(monkeypatch, handler)
    chunks = [part async for part in provider.stream([{"role": "user", "content": "hi"}])]
    assert chunks == ["hello ", "world"]


@pytest.mark.asyncio
async def test_malformed_sse_is_a_protocol_error(monkeypatch):
    async def handler(request):
        return httpx.Response(
            200,
            text='data: {"choices": [\n\ndata: [DONE]\n\n',
            headers={"content-type": "text/event-stream"},
        )

    provider = make_provider(monkeypatch, handler)
    with pytest.raises(ProviderProtocolError, match="malformed SSE"):
        _ = [part async for part in provider.stream([{"role": "user", "content": "hi"}])]


@pytest.mark.asyncio
async def test_incomplete_stream_is_a_protocol_error(monkeypatch):
    async def handler(request):
        return httpx.Response(
            200,
            text='data: {"choices":[{"delta":{"content":"partial"}}]}\n\n',
            headers={"content-type": "text/event-stream"},
        )

    provider = make_provider(monkeypatch, handler)
    with pytest.raises(ProviderProtocolError, match="before the"):
        _ = [part async for part in provider.stream([{"role": "user", "content": "hi"}])]


@pytest.mark.asyncio
async def test_upstream_disconnect_is_normalized_and_does_not_leak_transport_details(monkeypatch):
    async def handler(request):
        raise httpx.RemoteProtocolError("private socket detail", request=request)

    provider = make_provider(monkeypatch, handler)
    with pytest.raises(ProviderUnavailableError) as error:
        _ = [part async for part in provider.stream([{"role": "user", "content": "hi"}])]

    assert error.value.code == "inference_upstream_disconnected"
    assert str(error.value) == (
        "The local model server disconnected before completing the response."
    )
    assert "private socket detail" not in str(error.value)


@pytest.mark.asyncio
async def test_upstream_5xx_is_typed_unavailable(monkeypatch):
    async def handler(request):
        return httpx.Response(503)

    provider = make_provider(monkeypatch, handler)
    with pytest.raises(ProviderUnavailableError, match="HTTP 503"):
        _ = [part async for part in provider.stream([{"role": "user", "content": "hi"}])]


@pytest.mark.asyncio
async def test_timeout_is_typed(monkeypatch):
    async def handler(request):
        await asyncio.sleep(0.1)
        return httpx.Response(200, text="data: [DONE]\n\n")

    provider = make_provider(monkeypatch, handler)
    provider.overall_timeout = 0.01
    with pytest.raises(ProviderTimeoutError):
        _ = [part async for part in provider.stream([{"role": "user", "content": "hi"}])]


@pytest.mark.asyncio
async def test_concurrency_is_bounded_and_cancel_releases_slot(monkeypatch):
    active = 0
    peak = 0
    gate = asyncio.Event()

    async def handler(request):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        await gate.wait()
        active -= 1
        return httpx.Response(200, text="data: [DONE]\n\n")

    provider = make_provider(monkeypatch, handler)
    first = asyncio.create_task(_consume(provider, [{"role": "user", "content": "one"}]))
    await asyncio.sleep(0)
    second = asyncio.create_task(_consume(provider, [{"role": "user", "content": "two"}]))
    await asyncio.sleep(0.02)
    assert peak == 1
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    gate.set()
    await second
    assert peak == 1


@pytest.mark.asyncio
async def test_concurrency_limit_is_shared_across_provider_instances(monkeypatch):
    active = 0
    peak = 0
    entered = asyncio.Event()
    release = asyncio.Event()

    async def handler(request):
        nonlocal active, peak
        active += 1
        peak = max(peak, active)
        entered.set()
        await release.wait()
        active -= 1
        return httpx.Response(200, text="data: [DONE]\n\n")

    first_provider = make_provider(monkeypatch, handler)
    second_provider = OpenAICompatibleProvider()
    first = asyncio.create_task(
        _consume(first_provider, [{"role": "user", "content": "first"}])
    )
    await entered.wait()
    second = asyncio.create_task(
        _consume(second_provider, [{"role": "user", "content": "second"}])
    )
    await asyncio.sleep(0.02)

    assert peak == 1
    release.set()
    await asyncio.gather(first, second)
    assert peak == 1


@pytest.mark.asyncio
async def test_queue_wait_is_bounded_and_reports_overload(monkeypatch):
    entered = asyncio.Event()
    release = asyncio.Event()

    async def handler(request):
        entered.set()
        await release.wait()
        return httpx.Response(200, text="data: [DONE]\n\n")

    provider = make_provider(monkeypatch, handler)
    provider.overall_timeout = 0.03
    first = asyncio.create_task(_consume(provider, [{"role": "user", "content": "first"}]))
    await entered.wait()

    with pytest.raises(ProviderUnavailableError) as error:
        await _consume(provider, [{"role": "user", "content": "second"}])

    assert error.value.code == "inference_overloaded"
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first


@pytest.mark.asyncio
async def test_stream_rejects_a_different_reported_model_identity(monkeypatch):
    async def handler(request):
        return httpx.Response(
            200,
            text=(
                'data: {"model":"unexpected-model","choices":[{"delta":{"content":"wrong"}}]}\n\n'
                "data: [DONE]\n\n"
            ),
            headers={"content-type": "text/event-stream"},
        )

    provider = make_provider(monkeypatch, handler)
    with pytest.raises(ProviderProtocolError, match="different model identity"):
        _ = [
            part
            async for part in provider.stream([{"role": "user", "content": "hi"}])
        ]


@pytest.mark.asyncio
async def test_generation_smoke_test_executes_real_stream_and_discards_output(monkeypatch):
    requests = []

    async def handler(request):
        requests.append(request)
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "small-local-test"}]})
        if request.url.path == "/health":
            return httpx.Response(200)
        if request.url.path == "/v1/chat/completions":
            return httpx.Response(
                200,
                text=(
                    'data: {"choices":[{"delta":{"content":"hello"}}]}\n\n'
                    "data: [DONE]\n\n"
                ),
                headers={"content-type": "text/event-stream"},
            )
        return httpx.Response(404)

    provider = make_provider(monkeypatch, handler)
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "llama.cpp")
    result = await provider.generation_smoke_test()

    assert result.verified is True
    assert result.model_id == "small-local-test"
    assert result.actual_model == "small-local-test"
    assert result.elapsed_ms is not None
    assert [request.url.path for request in requests] == [
        "/v1/models",
        "/health",
        "/v1/chat/completions",
    ]
    assert "hello" not in result.model_dump_json()


@pytest.mark.asyncio
async def test_generation_smoke_test_does_not_run_when_runtime_is_unhealthy(monkeypatch):
    requests = []

    async def handler(request):
        requests.append(request.url.path)
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "small-local-test"}]})
        if request.url.path == "/health":
            return httpx.Response(503)
        return httpx.Response(200, text="unexpected generation")

    provider = make_provider(monkeypatch, handler)
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "llama.cpp")
    result = await provider.generation_smoke_test()

    assert result.verified is False
    assert result.error_code == "model_not_loaded"
    assert requests == ["/v1/models", "/health"]


@pytest.mark.asyncio
async def test_generation_smoke_test_bounds_output_and_closes_stream(monkeypatch):
    requests = []

    async def handler(request):
        requests.append(request.url.path)
        if request.url.path == "/v1/models":
            return httpx.Response(200, json={"data": [{"id": "small-local-test"}]})
        if request.url.path == "/health":
            return httpx.Response(200)
        if request.url.path == "/v1/chat/completions":
            return httpx.Response(
                200,
                text=(
                    'data: {"choices":[{"delta":{"content":"' + ("x" * 9000) + '"}}]}\n\n'
                    "data: [DONE]\n\n"
                ),
                headers={"content-type": "text/event-stream"},
            )
        return httpx.Response(404)

    provider = make_provider(monkeypatch, handler)
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "inference_backend", "llama.cpp")
    result = await provider.generation_smoke_test()

    assert result.verified is False
    assert result.error_code == "inference_protocol_error"
    assert requests == ["/v1/models", "/health", "/v1/chat/completions"]


@pytest.mark.asyncio
async def test_generation_smoke_test_reports_missing_model_without_chat_call(monkeypatch):
    requests = []

    async def handler(request):
        requests.append(request)
        return httpx.Response(200, json={"data": [{"id": "different-model"}]})

    provider = make_provider(monkeypatch, handler)
    result = await provider.generation_smoke_test()

    assert result.verified is False
    assert result.error_code == "configured_model_not_loaded"
    assert len(requests) == 1


async def _consume(provider: OpenAICompatibleProvider, messages: list[dict[str, str]]) -> list[str]:
    return [
        chunk
        async for chunk in provider.stream(
            messages, GenerationOptions(max_tokens=8)
        )
    ]

from __future__ import annotations

import asyncio
import json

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
async def test_health_requires_success_status(monkeypatch):
    async def handler(request):
        return httpx.Response(401)

    provider = make_provider(monkeypatch, handler)
    assert await provider.health() is False


@pytest.mark.asyncio
async def test_health_accepts_success_status(monkeypatch):
    async def handler(request):
        return httpx.Response(200, json={"data": []})

    provider = make_provider(monkeypatch, handler)
    assert await provider.health() is True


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
    first = asyncio.create_task(
        _consume(provider, [{"role": "user", "content": "one"}])
    )
    await asyncio.sleep(0)
    second = asyncio.create_task(
        _consume(provider, [{"role": "user", "content": "two"}])
    )
    await asyncio.sleep(0.02)
    assert peak == 1
    first.cancel()
    with pytest.raises(asyncio.CancelledError):
        await first
    gate.set()
    await second
    assert peak == 1


async def _consume(provider: OpenAICompatibleProvider, messages: list[dict[str, str]]) -> list[str]:
    return [chunk async for chunk in provider.stream(messages, GenerationOptions(max_tokens=8))]

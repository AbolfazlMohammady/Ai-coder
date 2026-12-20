import json

import httpx
import pytest

from app.providers.base import GenerationOptions
from app.providers.openai_compatible import OpenAICompatibleProvider


@pytest.mark.asyncio
async def test_stream_parses_openai_compatible_sse(monkeypatch):
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "llm_base_url", "http://runtime:8000/v1")
    monkeypatch.setattr(openai_compatible.settings, "llm_model", "test-model")
    monkeypatch.setattr(openai_compatible.settings, "llm_api_key", "local")
    provider = OpenAICompatibleProvider()

    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.url.path == "/v1/chat/completions"
        body = json.loads(request.content)
        assert body["model"] == "test-model"
        assert body["max_tokens"] == 12
        return httpx.Response(
            200,
            text='data: {"choices":[{"delta":{"content":"hello"}}]}\\n\\ndata: [DONE]\\n\\n',
            headers={"content-type": "text/event-stream"},
        )

    monkeypatch.setattr(httpx, "AsyncClient", lambda **kwargs: _MockAsyncClient(handler))
    pieces = [
        piece async for piece in provider.stream(
            [{"role": "user", "content": "hi"}],
            GenerationOptions(max_tokens=12),
        )
    ]
    assert pieces == ["hello"]


class _MockStreamResponse:
    def __init__(self, response: httpx.Response):
        self.response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return None

    def raise_for_status(self):
        self.response.raise_for_status()

    async def aiter_lines(self):
        async for line in self.response.aiter_lines():
            yield line


class _MockAsyncClient:
    def __init__(self, handler):
        self.handler = handler

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return None

    def stream(self, *_args, **_kwargs):
        async def make_response():
            return await self.handler(_args[0] if _args else _kwargs.get("url"))
        # httpx AsyncClient.stream is a context manager; provide the same minimal shape.
        return _StreamContext(self.handler, _kwargs)


class _StreamContext:
    def __init__(self, handler, kwargs):
        self.handler = handler
        self.kwargs = kwargs

    async def __aenter__(self):
        request = httpx.Request("POST", "http://runtime:8000/v1/chat/completions", content=json.dumps(self.kwargs.get("json", {})))
        return _MockStreamResponse(await self.handler(request))

    async def __aexit__(self, *_):
        return None

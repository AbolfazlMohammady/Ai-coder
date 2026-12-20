import json

import httpx
import pytest

from app.providers.base import GenerationOptions
from app.providers.openai_compatible import OpenAICompatibleProvider


class MockStream:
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


class MockClient:
    def __init__(self, response: httpx.Response):
        self.response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return None

    def stream(self, *_args, **_kwargs):
        return MockStream(self.response)


@pytest.mark.asyncio
async def test_stream_parses_openai_compatible_sse(monkeypatch):
    from app.providers import openai_compatible

    monkeypatch.setattr(openai_compatible.settings, "llm_base_url", "http://runtime:8000/v1")
    monkeypatch.setattr(openai_compatible.settings, "llm_model", "test-model")
    monkeypatch.setattr(openai_compatible.settings, "llm_api_key", "local")
    response = httpx.Response(
        200,
        text=(
            'data: {"choices":[{"delta":{"content":"hello"}}]}\\n\\n'
            "data: [DONE]\\n\\n"
        ),
        headers={"content-type": "text/event-stream"},
    )
    monkeypatch.setattr(
        httpx, "AsyncClient", lambda **kwargs: MockClient(response)
    )
    provider = OpenAICompatibleProvider()
    pieces = [
        piece
        async for piece in provider.stream(
            [{"role": "user", "content": "hi"}],
            GenerationOptions(max_tokens=12),
        )
    ]
    assert pieces == ["hello"]

import json
from collections.abc import AsyncIterator

import httpx

from app.config import settings


class OpenAICompatibleProvider:
    async def stream(self, messages: list[dict[str, str]]) -> AsyncIterator[str]:
        if not settings.llm_api_key:
            raise RuntimeError("LLM_API_KEY is not configured. Add a provider API key to .env.")

        url = f"{settings.llm_base_url.rstrip('/')}/chat/completions"
        headers = {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}
        payload = {"model": settings.llm_model, "messages": messages, "stream": True}

        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            async with client.stream("POST", url, headers=headers, json=payload) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data: "):
                        continue
                    data = line[6:]
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        content = chunk["choices"][0]["delta"].get("content")
                        if isinstance(content, str) and content:
                            yield content
                    except (ValueError, KeyError, IndexError, TypeError):
                        continue

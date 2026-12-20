import json
from collections.abc import AsyncIterator
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.providers.base import GenerationOptions


class OpenAICompatibleProvider:
    """Adapter for self-hosted runtimes exposing the OpenAI chat-completions protocol.

    The default target is a private Docker service. Remote endpoints must be explicitly
    configured by an operator; no vendor-hosted endpoint is selected implicitly.
    """

    def __init__(self) -> None:
        self.base_url = settings.llm_base_url.rstrip("/")
        parsed = urlparse(self.base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("LLM_BASE_URL must be an absolute HTTP(S) URL.")
        self.timeout = httpx.Timeout(settings.llm_timeout_seconds, connect=10.0)

    @property
    def _headers(self) -> dict[str, str]:
        # A local runtime may ignore the bearer token; keeping it configurable allows
        # an authenticated internal gateway without hard-coding a cloud credential.
        return {"Authorization": f"Bearer {settings.llm_api_key}", "Content-Type": "application/json"}

    async def health(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                response = await client.get(f"{self.base_url}/models", headers=self._headers)
            return response.status_code < 500
        except httpx.HTTPError:
            return False

    async def stream(
        self,
        messages: list[dict[str, str]],
        options: GenerationOptions | None = None,
    ) -> AsyncIterator[str]:
        generation = options or GenerationOptions(
            temperature=settings.llm_temperature,
            max_tokens=settings.llm_max_tokens,
        )
        payload: dict[str, object] = {
            "model": settings.llm_model,
            "messages": messages,
            "stream": True,
            "temperature": generation.temperature,
            "top_p": generation.top_p,
            "max_tokens": generation.max_tokens,
        }
        if generation.seed is not None:
            payload["seed"] = generation.seed
        if generation.stop:
            payload["stop"] = generation.stop
        # reasoning_effort is intentionally not sent generically: engines and models
        # use different parameter names. A future adapter can map it per model profile.

        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._headers,
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        break
                    try:
                        chunk = json.loads(data)
                        choices = chunk.get("choices", [])
                        delta = choices[0].get("delta", {}) if choices else {}
                        content = delta.get("content")
                        if isinstance(content, str) and content:
                            yield content
                    except (ValueError, KeyError, IndexError, TypeError):
                        # Ignore non-content protocol frames, not provider failures.
                        continue

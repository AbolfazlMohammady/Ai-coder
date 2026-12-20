import asyncio
import json
from collections.abc import AsyncIterator
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.providers.base import GenerationOptions


class ProviderError(RuntimeError):
    """Base error for safe, user-presentable local inference failures."""


class ProviderUnavailableError(ProviderError):
    """The configured local model server could not be reached."""


class ProviderTimeoutError(ProviderError):
    """The configured local model server exceeded a request deadline."""


class ProviderProtocolError(ProviderError):
    """The local model server returned an invalid or incomplete stream."""


class OpenAICompatibleProvider:
    """Bounded streaming adapter for a self-hosted OpenAI-compatible runtime."""

    def __init__(self) -> None:
        self.base_url = settings.llm_base_url.rstrip("/")
        parsed = urlparse(self.base_url)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("LLM_BASE_URL must be an absolute HTTP(S) URL.")
        self.timeout = httpx.Timeout(
            settings.llm_read_timeout_seconds,
            connect=settings.llm_connect_timeout_seconds,
            read=settings.llm_read_timeout_seconds,
            write=settings.llm_connect_timeout_seconds,
            pool=settings.llm_connect_timeout_seconds,
        )
        self.overall_timeout = settings.llm_timeout_seconds
        self._semaphore = asyncio.Semaphore(settings.llm_max_concurrency)

    @property
    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {settings.llm_api_key}",
            "Content-Type": "application/json",
        }

    async def health(self) -> bool:
        """Return true only when the configured local model endpoint responds 2xx."""
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                response = await client.get(f"{self.base_url}/models", headers=self._headers)
            return 200 <= response.status_code < 300
        except (httpx.HTTPError, asyncio.TimeoutError):
            return False

    async def stream(
        self, messages: list[dict[str, str]], options: GenerationOptions | None = None
    ) -> AsyncIterator[str]:
        generation = options or GenerationOptions(
            temperature=settings.llm_temperature, max_tokens=settings.llm_max_tokens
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

        # The lease remains held for the complete stream and is released on close/cancel.
        async with self._semaphore:
            try:
                async with asyncio.timeout(self.overall_timeout):
                    async for piece in self._stream_request(payload):
                        yield piece
            except TimeoutError as exc:
                raise ProviderTimeoutError(
                    "The local model request exceeded LLM_TIMEOUT_SECONDS."
                ) from exc
            except httpx.TimeoutException as exc:
                raise ProviderTimeoutError(
                    "The local model server timed out while processing the request."
                ) from exc
            except httpx.HTTPStatusError as exc:
                status = exc.response.status_code
                if status >= 500 or status in {408, 425, 429}:
                    raise ProviderUnavailableError(
                        f"The local model server returned HTTP {status}."
                    ) from exc
                raise ProviderProtocolError(
                    f"The local model server rejected the request with HTTP {status}."
                ) from exc
            except httpx.ConnectError as exc:
                raise ProviderUnavailableError(
                    "The configured local model server is unavailable."
                ) from exc
            except httpx.HTTPError as exc:
                raise ProviderUnavailableError(
                    "Communication with the configured local model server failed."
                ) from exc

    async def _stream_request(self, payload: dict[str, Any]) -> AsyncIterator[str]:
        received_done = False
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/chat/completions",
                headers=self._headers,
                json=payload,
            ) as response:
                response.raise_for_status()
                async for line in response.aiter_lines():
                    if not line or not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if data == "[DONE]":
                        received_done = True
                        break
                    try:
                        chunk = json.loads(data)
                    except json.JSONDecodeError as exc:
                        raise ProviderProtocolError(
                            "The local model server emitted malformed SSE JSON."
                        ) from exc
                    if not isinstance(chunk, dict):
                        raise ProviderProtocolError(
                            "The local model server emitted a non-object SSE event."
                        )
                    choices = chunk.get("choices")
                    if not isinstance(choices, list):
                        raise ProviderProtocolError(
                            "The local model server emitted an invalid choices field."
                        )
                    if not choices:
                        continue
                    choice = choices[0]
                    if not isinstance(choice, dict):
                        raise ProviderProtocolError(
                            "The local model server emitted an invalid choice."
                        )
                    delta = choice.get("delta", {})
                    if not isinstance(delta, dict):
                        raise ProviderProtocolError(
                            "The local model server emitted an invalid delta."
                        )
                    content = delta.get("content")
                    if isinstance(content, str) and content:
                        yield content
        if not received_done:
            raise ProviderProtocolError(
                "The local model stream ended before the [DONE] sentinel."
            )

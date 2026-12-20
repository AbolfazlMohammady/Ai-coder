import asyncio
import json
from collections.abc import AsyncIterator
from time import perf_counter
from typing import Any
from urllib.parse import urlparse

import httpx

from app.config import settings
from app.providers.base import GenerationOptions, ProviderHealth
from app.providers.metrics import (
    INFERENCE_DURATION,
    INFERENCE_REQUESTS,
    INFERENCE_TIME_TO_FIRST_TOKEN,
    normalize_backend,
)


class ProviderError(RuntimeError):
    """Base error for safe, normalized local inference failures."""

    code = "inference_error"

    def __init__(self, message: str, *, code: str | None = None) -> None:
        super().__init__(message)
        self.code = code or self.code

    def as_dict(self) -> dict[str, str]:
        """Return a stable public error shape without transport internals."""
        return {"code": self.code, "message": str(self)}


class ProviderUnavailableError(ProviderError):
    """The configured local model server could not be reached."""

    code = "inference_unavailable"


class ProviderTimeoutError(ProviderError):
    """The configured local model server exceeded a request deadline."""

    code = "inference_timeout"


class ProviderProtocolError(ProviderError):
    """The local model server returned an invalid or incomplete stream."""

    code = "inference_protocol_error"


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

    async def health_status(self) -> ProviderHealth:
        """Probe the local model catalog and verify the configured model identity."""
        configured_model = settings.llm_model
        try:
            async with httpx.AsyncClient(timeout=httpx.Timeout(5.0)) as client:
                response = await client.get(f"{self.base_url}/models", headers=self._headers)
        except (httpx.TimeoutException, asyncio.TimeoutError):
            return self._failed_status(
                configured_model, "inference_timeout", "The local inference service timed out."
            )
        except httpx.HTTPError:
            return self._failed_status(
                configured_model,
                "inference_unavailable",
                "The configured local inference service could not be reached.",
            )

        if response.status_code in {401, 403}:
            return self._failed_status(
                configured_model,
                "inference_auth_failed",
                "The local inference service rejected its configured credentials.",
                service_available=True,
            )
        if response.status_code == 404:
            return self._failed_status(
                configured_model,
                "inference_endpoint_not_found",
                "The configured local inference service does not expose the model catalog endpoint.",
                service_available=False,
            )
        if response.status_code == 429:
            return self._failed_status(
                configured_model,
                "inference_rate_limited",
                "The local inference service is temporarily rate limited.",
                service_available=True,
            )
        if response.status_code >= 500:
            return self._failed_status(
                configured_model,
                "inference_upstream_error",
                "The local inference service reported an internal error.",
                service_available=False,
            )
        if not 200 <= response.status_code < 300:
            return self._failed_status(
                configured_model,
                "inference_endpoint_rejected",
                "The local inference service rejected the model status request.",
                service_available=True,
            )

        try:
            payload = response.json()
        except (ValueError, json.JSONDecodeError):
            return self._failed_status(
                configured_model,
                "inference_protocol_error",
                "The local inference service returned an invalid model catalog.",
                service_available=True,
            )

        entries = payload.get("data") if isinstance(payload, dict) else None
        if not isinstance(entries, list):
            return self._failed_status(
                configured_model,
                "inference_protocol_error",
                "The local inference service returned an invalid model catalog.",
                service_available=True,
            )

        model_ids = sorted(
            {
                entry["id"].strip()
                for entry in entries
                if isinstance(entry, dict)
                and isinstance(entry.get("id"), str)
                and entry["id"].strip()
            }
        )
        model_loaded = configured_model in model_ids
        visible_models = model_ids[:32]
        if model_loaded and configured_model not in visible_models:
            visible_models[-1] = configured_model
            visible_models.sort()
        actual_model = (
            configured_model
            if model_loaded
            else model_ids[0]
            if len(model_ids) == 1
            else None
        )
        error_code = None if model_loaded else "configured_model_not_loaded"
        message = (
            None
            if model_loaded
            else "The inference service is reachable, but the configured model is not loaded."
        )
        return ProviderHealth(
            mode="local",
            backend=normalize_backend(settings.inference_backend),
            provider_available=True,
            inference_service_available=True,
            model_loaded=model_loaded,
            configured_model=configured_model,
            actual_model=actual_model,
            available_models=visible_models,
            error_code=error_code,
            message=message,
        )

    @staticmethod
    def _failed_status(
        configured_model: str,
        error_code: str,
        message: str,
        *,
        service_available: bool = False,
    ) -> ProviderHealth:
        return ProviderHealth(
            mode="local",
            backend=normalize_backend(settings.inference_backend),
            provider_available=False,
            inference_service_available=service_available,
            model_loaded=False,
            configured_model=configured_model,
            error_code=error_code,
            message=message,
        )

    async def health(self) -> bool:
        """Return true only when the model catalog probe succeeds."""
        status = await self.health_status()
        return status.provider_available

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

        backend = normalize_backend(settings.inference_backend)
        started = perf_counter()
        first_token = False
        outcome = "success"
        error_code = "none"
        try:
            # The lease remains held for the complete stream and is released on close/cancel.
            async with self._semaphore:
                try:
                    async with asyncio.timeout(self.overall_timeout):
                        async for piece in self._stream_request(payload):
                            if not first_token:
                                INFERENCE_TIME_TO_FIRST_TOKEN.labels(
                                    mode="local", backend=backend
                                ).observe(perf_counter() - started)
                                first_token = True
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
                    if status in {401, 403}:
                        raise ProviderUnavailableError(
                            "The local model server rejected its configured credentials.",
                            code="inference_auth_failed",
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
        except ProviderError as exc:
            outcome = "error"
            error_code = exc.code
            raise
        except asyncio.CancelledError:
            outcome = "cancelled"
            error_code = "cancelled"
            raise
        finally:
            INFERENCE_REQUESTS.labels(
                mode="local",
                backend=backend,
                outcome=outcome,
                error_code=error_code,
            ).inc()
            INFERENCE_DURATION.labels(
                mode="local", backend=backend
            ).observe(perf_counter() - started)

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

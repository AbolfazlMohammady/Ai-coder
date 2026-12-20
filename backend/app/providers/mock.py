import hashlib
from collections.abc import AsyncIterator

from app.providers.base import (
    GenerationOptions,
    GenerationVerification,
    ProviderCapabilities,
    ProviderHealth,
)


class DeterministicMockProvider:
    """A deterministic demo provider; it does not execute an AI model."""

    label = "DEMO MOCK — NOT AN AI MODEL"

    async def health(self) -> bool:
        # The demo provider itself is available, but it is not an inference service.
        return True

    async def health_status(self) -> ProviderHealth:
        return ProviderHealth(
            mode="mock",
            backend="mock",
            provider_available=True,
            inference_service_available=False,
            inference_service_healthy=False,
            model_catalog_match=False,
            model_load_state="not_loaded",
            model_loaded=False,
            capabilities=ProviderCapabilities(),
            demo=True,
            error_code="demo_mode",
            message="Demo mode is active; no AI inference service or model is running.",
        )

    async def generation_smoke_test(self) -> GenerationVerification:
        return GenerationVerification(
            verified=False,
            model_id="mock",
            error_code="demo_mode",
            message="Generation verification is unavailable in deterministic demo mode.",
        )

    async def stream(
        self, messages: list[dict[str, str]], options: GenerationOptions | None = None
    ) -> AsyncIterator[str]:
        user_text = next(
            (item.get("content", "") for item in reversed(messages) if item.get("role") == "user"),
            "",
        )
        fingerprint = hashlib.sha256(user_text.encode("utf-8")).hexdigest()[:10]
        response = (
            f"[{self.label}] "
            f"Received {len(user_text)} characters. Request fingerprint: {fingerprint}. "
            "Set INFERENCE_MODE=local and configure a local model runtime for actual inference."
        )
        for token in response.split(" "):
            yield token + " "

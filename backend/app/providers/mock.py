from collections.abc import AsyncIterator
import hashlib

from app.providers.base import GenerationOptions


class DeterministicMockProvider:
    """A deterministic demo provider; it does not execute an AI model."""

    label = "DEMO MOCK — NOT AN AI MODEL"

    async def health(self) -> bool:
        return True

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

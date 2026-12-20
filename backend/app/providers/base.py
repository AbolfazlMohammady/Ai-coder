from collections.abc import AsyncIterator
from typing import Literal, Protocol

from pydantic import BaseModel, ConfigDict, Field


class GenerationOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")
    temperature: float = Field(default=0.7, ge=0, le=2)
    top_p: float = Field(default=0.95, gt=0, le=1)
    max_tokens: int = Field(default=2048, ge=1, le=131072)
    seed: int | None = None
    stop: list[str] = Field(default_factory=list)
    reasoning_effort: str | None = None


class ProviderHealth(BaseModel):
    """Sanitized, provider-neutral inference status for APIs and the product UI."""

    mode: Literal["mock", "local"]
    backend: str
    provider_available: bool
    inference_service_available: bool
    model_loaded: bool
    configured_model: str | None = None
    actual_model: str | None = None
    available_models: list[str] = Field(default_factory=list)
    demo: bool = False
    error_code: str | None = None
    message: str | None = None

    @property
    def ready(self) -> bool:
        return (
            self.mode == "local"
            and self.inference_service_available
            and self.model_loaded
        )


class ChatProvider(Protocol):
    async def stream(
        self, messages: list[dict[str, str]], options: GenerationOptions | None = None
    ) -> AsyncIterator[str]: ...

    async def health(self) -> bool: ...

    async def health_status(self) -> ProviderHealth: ...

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


class ProviderCapabilities(BaseModel):
    """Capabilities implemented by this adapter, not inferred from model marketing."""

    text_streaming: bool = False
    tool_calls: bool = False
    vision: bool = False
    embeddings: bool = False
    reasoning_effort: bool = False
    cooperative_cancellation: bool = False


class GenerationVerification(BaseModel):
    """Result of an explicit, bounded real-generation smoke test."""

    verified: bool
    model_id: str
    actual_model: str | None = None
    elapsed_ms: int | None = None
    error_code: str | None = None
    message: str | None = None


class ProviderHealth(BaseModel):
    """Sanitized, provider-neutral inference status for APIs and the product UI."""

    mode: Literal["mock", "local"]
    backend: str
    provider_available: bool
    inference_service_available: bool
    inference_service_healthy: bool = False
    model_catalog_match: bool = False
    model_load_state: Literal["loaded", "not_loaded", "unknown"] = "unknown"
    model_loaded: bool = False
    configured_model: str | None = None
    actual_model: str | None = None
    available_models: list[str] = Field(default_factory=list)
    capabilities: ProviderCapabilities = Field(default_factory=ProviderCapabilities)
    demo: bool = False
    error_code: str | None = None
    message: str | None = None

    @property
    def ready(self) -> bool:
        return (
            self.mode == "local"
            and self.inference_service_available
            and self.inference_service_healthy
            and self.model_catalog_match
            and self.model_loaded
        )


class ChatProvider(Protocol):
    async def stream(
        self, messages: list[dict[str, str]], options: GenerationOptions | None = None
    ) -> AsyncIterator[str]: ...

    async def health(self) -> bool: ...

    async def health_status(self) -> ProviderHealth: ...

    async def generation_smoke_test(self) -> GenerationVerification: ...

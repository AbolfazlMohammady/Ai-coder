from collections.abc import AsyncIterator
from typing import Protocol

from pydantic import BaseModel, ConfigDict, Field


class GenerationOptions(BaseModel):
    model_config = ConfigDict(extra="forbid")

    temperature: float = Field(default=0.7, ge=0, le=2)
    top_p: float = Field(default=0.95, gt=0, le=1)
    max_tokens: int = Field(default=2048, ge=1, le=131072)
    seed: int | None = None
    stop: list[str] = Field(default_factory=list)
    reasoning_effort: str | None = None


class ModelCapabilities(BaseModel):
    model_id: str
    context_length: int | None = None
    max_output_tokens: int | None = None
    streaming: bool = True
    tool_calling: bool = False
    vision: bool = False
    embeddings: bool = False
    reranking: bool = False
    reasoning_effort_levels: list[str] = Field(default_factory=list)


class ChatProvider(Protocol):
    async def stream(
        self,
        messages: list[dict[str, str]],
        options: GenerationOptions | None = None,
    ) -> AsyncIterator[str]: ...

    async def health(self) -> bool: ...

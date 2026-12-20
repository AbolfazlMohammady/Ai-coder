"""Typed contracts shared by ingestion and model adapters."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import StrEnum
from typing import Protocol, Sequence


class MemoryScope(StrEnum):
    CONVERSATION = "conversation"
    USER = "user"
    PROJECT = "project"
    WORKSPACE = "workspace"
    KNOWLEDGE_BASE = "knowledge_base"


class Modality(StrEnum):
    TEXT = "text"
    IMAGE = "image"
    DOCUMENT = "document"


@dataclass(frozen=True, slots=True)
class ScopeRef:
    """Opaque scope supplied by a trusted future identity/authorization layer."""
    scope: MemoryScope
    scope_id: str
    owner_user_id: str | None = None

    def __post_init__(self) -> None:
        if not self.scope_id or not self.scope_id.strip():
            raise ValueError("scope_id is required")
        if len(self.scope_id) > 200:
            raise ValueError("scope_id must be at most 200 characters")
        if self.owner_user_id is not None and not self.owner_user_id.strip():
            raise ValueError("owner_user_id cannot be blank")


@dataclass(frozen=True, slots=True)
class SourceMetadata:
    filename: str
    media_type: str
    size_bytes: int
    sha256: str
    source_uri: str | None = None
    language: str | None = None
    attributes: dict[str, str | int | float | bool | None] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class TextDocument:
    text: str
    metadata: SourceMetadata
    page_count: int | None = None
    warnings: tuple[str, ...] = ()


class EmbeddingAdapter(Protocol):
    """Concrete model adapter; no fake or deterministic fallback is supplied."""
    @property
    def model_id(self) -> str: ...
    @property
    def dimensions(self) -> int: ...
    async def embed_documents(self, texts: Sequence[str]) -> list[list[float]]: ...
    async def embed_query(self, text: str) -> list[float]: ...


@dataclass(frozen=True, slots=True)
class VisionRequest:
    asset_id: str
    media_type: str
    content: bytes
    prompt: str


@dataclass(frozen=True, slots=True)
class VisionResult:
    model_id: str
    text: str
    usage: dict[str, int] = field(default_factory=dict)


class VisionAdapter(Protocol):
    @property
    def model_id(self) -> str: ...
    async def describe(self, request: VisionRequest) -> VisionResult: ...

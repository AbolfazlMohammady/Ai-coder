"""Scope-checked persistence helpers for knowledge and memory records."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge.chunking import chunk_text
from app.knowledge.models import KnowledgeChunk, KnowledgeSource, MemoryRecord
from app.knowledge.types import EmbeddingAdapter, ScopeRef


async def ingest_text(
    session: AsyncSession,
    *,
    scope: ScopeRef,
    filename: str,
    media_type: str,
    text: str,
    sha256: str,
    size_bytes: int,
    metadata: dict | None = None,
    embedding_adapter: EmbeddingAdapter | None = None,
    chunk_size: int = 1200,
    overlap: int = 160,
) -> KnowledgeSource:
    source = KnowledgeSource(
        scope_type=scope.scope.value,
        scope_id=scope.scope_id,
        owner_user_id=scope.owner_user_id,
        filename=filename,
        media_type=media_type,
        size_bytes=size_bytes,
        sha256=sha256,
        parser_status="processing",
        source_metadata=metadata or {},
    )
    session.add(source)
    await session.flush()
    chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    if embedding_adapter is not None and chunks:
        vectors = await embedding_adapter.embed_documents([item.text for item in chunks])
        if len(vectors) != len(chunks):
            raise ValueError("Embedding adapter returned an unexpected number of vectors")
        if any(len(vector) != embedding_adapter.dimensions for vector in vectors):
            raise ValueError("Embedding adapter returned an invalid vector dimension")
        # Vectors are validated here; persistence waits for the pgvector dimension migration.
        for vector in vectors:
            if any(not isinstance(value, (float, int)) for value in vector):
                raise ValueError("Embedding adapter returned non-numeric values")
    for item in chunks:
        session.add(KnowledgeChunk(
            source_id=source.id,
            scope_type=scope.scope.value,
            scope_id=scope.scope_id,
            chunk_index=item.index,
            content=item.text,
            start_offset=item.start_offset,
            end_offset=item.end_offset,
            embedding_model=embedding_adapter.model_id if embedding_adapter else None,
        ))
    source.parser_status = "indexed" if chunks else "empty"
    await session.flush()
    return source


async def get_source(session: AsyncSession, *, scope: ScopeRef, source_id: UUID) -> KnowledgeSource | None:
    return await session.scalar(select(KnowledgeSource).where(
        KnowledgeSource.id == source_id,
        KnowledgeSource.scope_type == scope.scope.value,
        KnowledgeSource.scope_id == scope.scope_id,
    ))


async def delete_source(session: AsyncSession, *, scope: ScopeRef, source_id: UUID) -> bool:
    source = await get_source(session, scope=scope, source_id=source_id)
    if source is None:
        return False
    await session.execute(delete(KnowledgeChunk).where(
        KnowledgeChunk.source_id == source_id,
        KnowledgeChunk.scope_type == scope.scope.value,
        KnowledgeChunk.scope_id == scope.scope_id,
    ))
    await session.delete(source)
    await session.flush()
    return True


async def save_memory(
    session: AsyncSession,
    *,
    scope: ScopeRef,
    title: str,
    content: str,
    category: str = "fact",
    source_refs: list | None = None,
    confidence: float = 1.0,
    visibility: str = "private",
    expires_at: datetime | None = None,
) -> MemoryRecord:
    if not title.strip() or not content.strip():
        raise ValueError("Memory title and content are required")
    if not 0 <= confidence <= 1:
        raise ValueError("confidence must be between zero and one")
    if visibility not in {"private", "scope"}:
        raise ValueError("visibility must be private or scope")
    record = MemoryRecord(
        scope_type=scope.scope.value,
        scope_id=scope.scope_id,
        owner_user_id=scope.owner_user_id,
        category=category,
        title=title.strip(),
        content=content.strip(),
        source_refs=source_refs or [],
        confidence=confidence,
        visibility=visibility,
        expires_at=expires_at,
    )
    session.add(record)
    await session.flush()
    return record


async def list_memories(
    session: AsyncSession, *, scope: ScopeRef, include_expired: bool = False
) -> list[MemoryRecord]:
    query = select(MemoryRecord).where(
        MemoryRecord.scope_type == scope.scope.value,
        MemoryRecord.scope_id == scope.scope_id,
    )
    if not include_expired:
        query = query.where(
            (MemoryRecord.expires_at.is_(None)) | (MemoryRecord.expires_at > datetime.now(timezone.utc))
        )
    result = await session.scalars(query.order_by(MemoryRecord.updated_at.desc()))
    return list(result.all())


async def delete_memory(session: AsyncSession, *, scope: ScopeRef, memory_id: UUID) -> bool:
    record = await session.scalar(select(MemoryRecord).where(
        MemoryRecord.id == memory_id,
        MemoryRecord.scope_type == scope.scope.value,
        MemoryRecord.scope_id == scope.scope_id,
    ))
    if record is None:
        return False
    await session.delete(record)
    await session.flush()
    return True

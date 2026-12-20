"""Knowledge ingestion task body registered with the generic jobs runtime."""
from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import delete, select

from app.db import SessionLocal
from app.jobs.registry import PermanentJobError, register_handler
from app.knowledge.chunking import chunk_text
from app.knowledge.models import KnowledgeChunk, KnowledgeSource
from app.knowledge.types import MemoryScope, ScopeRef


async def process_knowledge_ingestion(payload: dict[str, Any], job_id: str) -> dict[str, Any]:
    """Index one staged source with short transactions and deletion-safe finalization."""
    if set(payload) != {"source_id", "scope_type", "scope_id"}:
        raise PermanentJobError("invalid_knowledge_payload")
    try:
        source_id = UUID(payload["source_id"])
        scope = ScopeRef(MemoryScope(payload["scope_type"]), payload["scope_id"])
    except (TypeError, ValueError, AttributeError) as exc:
        raise PermanentJobError("invalid_knowledge_scope") from exc

    async with SessionLocal() as session:
        async with session.begin():
            source = await session.scalar(
                select(KnowledgeSource).where(
                    KnowledgeSource.id == source_id,
                    KnowledgeSource.scope_type == scope.scope.value,
                    KnowledgeSource.scope_id == scope.scope_id,
                ).with_for_update()
            )
            if source is None:
                return {"status": "source_deleted"}
            if source.parser_status in {"indexed", "empty"}:
                return {"status": source.parser_status, "source_id": str(source.id), "duplicate": True}
            if source.parser_status != "processing" or source.pending_text is None:
                raise PermanentJobError("knowledge_source_not_staged")
            staged_text = source.pending_text
            source_digest = source.sha256

    try:
        chunks = chunk_text(staged_text)
    except (TypeError, ValueError) as exc:
        async with SessionLocal() as session:
            async with session.begin():
                source = await session.scalar(
                    select(KnowledgeSource).where(
                        KnowledgeSource.id == source_id,
                        KnowledgeSource.scope_type == scope.scope.value,
                        KnowledgeSource.scope_id == scope.scope_id,
                    ).with_for_update()
                )
                if source is not None and source.parser_status == "processing":
                    source.parser_status = "failed"
                    source.parser_error = "invalid_source_content"
                    source.pending_text = None
        raise PermanentJobError("invalid_source_content") from exc

    async with SessionLocal() as session:
        async with session.begin():
            source = await session.scalar(
                select(KnowledgeSource).where(
                    KnowledgeSource.id == source_id,
                    KnowledgeSource.scope_type == scope.scope.value,
                    KnowledgeSource.scope_id == scope.scope_id,
                ).with_for_update()
            )
            # A delete or replacement while chunking wins. Never resurrect derived rows.
            if source is None:
                return {"status": "source_deleted"}
            if source.parser_status in {"indexed", "empty"}:
                return {"status": source.parser_status, "source_id": str(source.id), "duplicate": True}
            if source.parser_status != "processing" or source.sha256 != source_digest:
                return {"status": "source_changed"}
            await session.execute(delete(KnowledgeChunk).where(
                KnowledgeChunk.source_id == source_id,
                KnowledgeChunk.scope_type == scope.scope.value,
                KnowledgeChunk.scope_id == scope.scope_id,
            ))
            for item in chunks:
                session.add(KnowledgeChunk(
                    source_id=source_id, scope_type=scope.scope.value, scope_id=scope.scope_id,
                    chunk_index=item.index, content=item.text,
                    start_offset=item.start_offset, end_offset=item.end_offset,
                    embedding_model=None,
                ))
            source.parser_status = "indexed" if chunks else "empty"
            source.parser_error = None
            source.pending_text = None
            status = source.parser_status
    return {
        "status": status,
        "source_id": str(source_id),
        "chunk_count": len(chunks),
        "job_id": job_id,
    }


register_handler("knowledge.ingest", process_knowledge_ingestion)

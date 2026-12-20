"""Knowledge extraction/chunking task registered with the generic jobs runtime."""
from __future__ import annotations

from typing import Any
from uuid import UUID

from sqlalchemy import delete, select

from app.db import SessionLocal
from app.jobs.registry import PermanentJobError, register_handler
from app.knowledge.chunking import chunk_text
from app.knowledge.extraction import FileProcessingError, extract_file
from app.knowledge.models import KnowledgeChunk, KnowledgeSource
from app.knowledge.types import MemoryScope, ScopeRef


async def _mark_source_failed(source_id: UUID, scope: ScopeRef, error_code: str) -> None:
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
                source.parser_error = error_code
                source.pending_text = None
                source.pending_content = None


async def process_knowledge_ingestion(payload: dict[str, Any], job_id: str) -> dict[str, Any]:
    """Extract and index one staged source using short, deletion-safe transactions."""
    if not isinstance(payload, dict) or set(payload) != {"source_id", "scope_type", "scope_id"}:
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
            if source.parser_status != "processing":
                raise PermanentJobError("knowledge_source_not_staged")
            staged_text = source.pending_text
            staged_content = source.pending_content
            source_digest = source.sha256
            filename = source.filename
            media_type = source.media_type
            if (staged_text is None) == (staged_content is None):
                raise PermanentJobError("knowledge_source_not_staged")

    extraction_metadata: dict[str, Any] = {}
    if staged_content is not None:
        try:
            document = extract_file(filename, staged_content, media_type=media_type)
        except FileProcessingError as exc:
            await _mark_source_failed(source_id, scope, "file_extraction_failed")
            raise PermanentJobError("file_extraction_failed") from exc
        staged_text = document.text
        extraction_metadata = {
            "page_count": document.page_count,
            "warnings": list(document.warnings),
        }

    try:
        chunks = chunk_text(staged_text or "")
    except (TypeError, ValueError) as exc:
        await _mark_source_failed(source_id, scope, "invalid_source_content")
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
            # A delete or replacement while extracting/chunking wins. Never resurrect rows.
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
            source.pending_content = None
            if extraction_metadata:
                source.source_metadata = {
                    **(source.source_metadata or {}),
                    "extraction": extraction_metadata,
                }
            status = source.parser_status
    return {
        "status": status,
        "source_id": str(source_id),
        "chunk_count": len(chunks),
        "job_id": job_id,
    }


register_handler("knowledge.ingest", process_knowledge_ingestion)

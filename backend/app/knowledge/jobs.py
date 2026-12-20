"""Knowledge-owned staging and durable background-job submission.

The task payload contains identifiers only. Extracted text is staged in PostgreSQL
and is cleared after successful indexing or a permanent parser failure.
"""
from __future__ import annotations

import hashlib
import json
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs.contracts import JobSubmission
from app.jobs.models import BackgroundJob
from app.jobs.service import enqueue_job
from app.knowledge.models import KnowledgeSource
from app.knowledge.service import _validate_source
from app.knowledge.types import ScopeRef


def ingestion_idempotency_key(*, scope: ScopeRef, sha256: str) -> str:
    canonical = json.dumps(
        {"scope_type": scope.scope.value, "scope_id": scope.scope_id, "sha256": sha256.lower()},
        sort_keys=True, separators=(",", ":"), ensure_ascii=False,
    )
    return "knowledge-ingest-" + hashlib.sha256(canonical.encode("utf-8")).hexdigest()


async def enqueue_text_ingestion(
    session: AsyncSession, *, scope: ScopeRef, filename: str, media_type: str,
    text: str, sha256: str, size_bytes: int, metadata: dict | None = None,
) -> tuple[KnowledgeSource, BackgroundJob | None]:
    """Stage text and enqueue a durable job; caller owns the surrounding transaction."""
    _validate_source(
        scope=scope, filename=filename, media_type=media_type, text=text,
        sha256=sha256, size_bytes=size_bytes,
    )
    if metadata is not None and not isinstance(metadata, dict):
        raise ValueError("metadata must be an object")

    source = await session.scalar(
        select(KnowledgeSource).where(
            KnowledgeSource.scope_type == scope.scope.value,
            KnowledgeSource.scope_id == scope.scope_id,
            KnowledgeSource.sha256 == sha256.lower(),
        ).with_for_update()
    )
    if source is None:
        source = KnowledgeSource(
            scope_type=scope.scope.value, scope_id=scope.scope_id,
            owner_user_id=scope.owner_user_id, filename=filename.strip(),
            media_type=media_type.split(";", 1)[0].strip().lower(),
            size_bytes=size_bytes, sha256=sha256.lower(), parser_status="processing",
            parser_error=None, source_metadata=metadata or {}, pending_text=text,
        )
        session.add(source)
        await session.flush()
    elif source.parser_status in {"indexed", "empty"}:
        return source, None
    else:
        source.parser_status = "processing"
        source.parser_error = None
        source.pending_text = text
        if metadata:
            source.source_metadata = {**(source.source_metadata or {}), **metadata}
        await session.flush()

    request = JobSubmission(
        task_name="knowledge.ingest",
        payload={
            "source_id": str(source.id),
            "scope_type": scope.scope.value,
            "scope_id": scope.scope_id,
        },
        idempotency_key=ingestion_idempotency_key(scope=scope, sha256=sha256),
    )
    job = await enqueue_job(session, request)
    return source, job

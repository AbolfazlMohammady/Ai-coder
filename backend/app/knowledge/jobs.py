"""Knowledge-owned staging and durable background-job submission.

The task payload contains identifiers only. Extracted text is staged in PostgreSQL
and is cleared after successful indexing or a permanent parser failure.
"""
from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.jobs.contracts import JobSubmission
from app.jobs.models import BackgroundJob, OutboxMessage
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
    if metadata is not None:
        if not isinstance(metadata, dict):
            raise ValueError("metadata must be an object")
        try:
            metadata_json = json.dumps(
                metadata, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("metadata must contain finite JSON values") from exc
        if len(metadata_json.encode("utf-8")) > 16 * 1024:
            raise ValueError("metadata exceeds the 16 KiB limit")

    source = await session.scalar(
        select(KnowledgeSource).where(
            KnowledgeSource.scope_type == scope.scope.value,
            KnowledgeSource.scope_id == scope.scope_id,
            KnowledgeSource.sha256 == sha256.lower(),
        ).with_for_update()
    )
    if source is None:
        candidate = KnowledgeSource(
            scope_type=scope.scope.value, scope_id=scope.scope_id,
            owner_user_id=scope.owner_user_id, filename=filename.strip(),
            media_type=media_type.split(";", 1)[0].strip().lower(),
            size_bytes=size_bytes, sha256=sha256.lower(), parser_status="processing",
            parser_error=None, source_metadata=metadata or {}, pending_text=text,
        )
        try:
            async with session.begin_nested():
                session.add(candidate)
                await session.flush()
            source = candidate
        except IntegrityError:
            # A concurrent request won the scope+digest unique constraint.
            source = await session.scalar(
                select(KnowledgeSource).where(
                    KnowledgeSource.scope_type == scope.scope.value,
                    KnowledgeSource.scope_id == scope.scope_id,
                    KnowledgeSource.sha256 == sha256.lower(),
                ).with_for_update()
            )
            if source is None:
                raise
    if source.parser_status in {"indexed", "empty"}:
        return source, None
    else:
        source.parser_status = "processing"
        source.parser_error = None
        source.pending_text = text
        source.pending_content = None
        if metadata:
            source.source_metadata = {**(source.source_metadata or {}), **metadata}
        await session.flush()

    job = await _enqueue_source_job(session, source=source, scope=scope, sha256=sha256)
    return source, job


async def _enqueue_source_job(
    session: AsyncSession, *, source: KnowledgeSource, scope: ScopeRef, sha256: str,
) -> BackgroundJob:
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
    # A new explicit submission may recover a terminal failed/expired job. Keep
    # the durable job ID and idempotency key, but re-arm its outbox delivery.
    if job.status in {"failed", "expired"}:
        now = datetime.now(UTC)
        job.status = "queued"
        job.attempts = 0
        job.available_at = now
        job.started_at = None
        job.completed_at = None
        job.result = None
        job.error_code = None
        job.error_message = None
        job.updated_at = now
        outbox = await session.scalar(
            select(OutboxMessage).where(OutboxMessage.job_id == job.id).with_for_update()
        )
        if outbox is None:
            session.add(OutboxMessage(job_id=job.id, available_at=now))
        else:
            outbox.available_at = now
            outbox.locked_until = None
            outbox.published_at = None
            outbox.last_error_code = None
        await session.flush()
    return job


async def enqueue_file_ingestion(
    session: AsyncSession, *, scope: ScopeRef, filename: str, media_type: str,
    content: bytes, sha256: str, size_bytes: int, metadata: dict | None = None,
) -> tuple[KnowledgeSource, BackgroundJob]:
    """Stage original file bytes; extraction runs in the background worker."""
    from app.knowledge.service import MAX_SOURCE_BYTES

    if not isinstance(content, bytes) or not content:
        raise ValueError("file content must be non-empty bytes")
    if len(content) > MAX_SOURCE_BYTES or size_bytes != len(content):
        raise ValueError("file size is invalid or exceeds 25 MiB")
    actual_digest = hashlib.sha256(content).hexdigest()
    if not isinstance(sha256, str) or actual_digest != sha256.lower():
        raise ValueError("sha256 does not match the supplied file content")
    _validate_source(
        scope=scope, filename=filename, media_type=media_type, text="",
        sha256=sha256, size_bytes=size_bytes,
    )
    if metadata is not None:
        if not isinstance(metadata, dict):
            raise ValueError("metadata must be an object")
        try:
            metadata_json = json.dumps(
                metadata, separators=(",", ":"), ensure_ascii=False, allow_nan=False,
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("metadata must contain finite JSON values") from exc
        if len(metadata_json.encode("utf-8")) > 16 * 1024:
            raise ValueError("metadata exceeds the 16 KiB limit")

    source = await session.scalar(
        select(KnowledgeSource).where(
            KnowledgeSource.scope_type == scope.scope.value,
            KnowledgeSource.scope_id == scope.scope_id,
            KnowledgeSource.sha256 == sha256.lower(),
        ).with_for_update()
    )
    if source is None:
        candidate = KnowledgeSource(
            scope_type=scope.scope.value, scope_id=scope.scope_id,
            owner_user_id=scope.owner_user_id, filename=filename.strip(),
            media_type=media_type.split(";", 1)[0].strip().lower(),
            size_bytes=size_bytes, sha256=sha256.lower(), parser_status="processing",
            parser_error=None, source_metadata=metadata or {}, pending_text=None,
            pending_content=content,
        )
        try:
            async with session.begin_nested():
                session.add(candidate)
                await session.flush()
            source = candidate
        except IntegrityError:
            source = await session.scalar(
                select(KnowledgeSource).where(
                    KnowledgeSource.scope_type == scope.scope.value,
                    KnowledgeSource.scope_id == scope.scope_id,
                    KnowledgeSource.sha256 == sha256.lower(),
                ).with_for_update()
            )
            if source is None:
                raise
    if source.parser_status in {"indexed", "empty"}:
        return source, await _enqueue_source_job(
            session, source=source, scope=scope, sha256=sha256
        )
    source.parser_status = "processing"
    source.parser_error = None
    source.pending_text = None
    source.pending_content = content
    if metadata:
        source.source_metadata = {**(source.source_metadata or {}), **metadata}
    await session.flush()
    job = await _enqueue_source_job(session, source=source, scope=scope, sha256=sha256)
    return source, job

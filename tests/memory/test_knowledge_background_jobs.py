from __future__ import annotations

import hashlib

import pytest
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.types import Uuid as GenericUUID

from app.db import Base
from app.jobs.models import BackgroundJob, OutboxMessage
from app.jobs.registry import PermanentJobError
from app.knowledge import tasks
from app.knowledge.jobs import enqueue_file_ingestion, enqueue_text_ingestion
from app.knowledge.models import KnowledgeChunk, KnowledgeSource, MemoryRecord
from app.knowledge.service import delete_source
from app.knowledge.types import MemoryScope, ScopeRef


@pytest.fixture
async def db_factory(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    for table in (
        KnowledgeSource.__table__, KnowledgeChunk.__table__, MemoryRecord.__table__,
        BackgroundJob.__table__, OutboxMessage.__table__,
    ):
        for column in table.columns:
            if isinstance(column.type, UUID):
                column.type = GenericUUID(as_uuid=True)
            elif isinstance(column.type, JSONB):
                column.type = SQLiteJSON()
    tables = [
        KnowledgeSource.__table__, KnowledgeChunk.__table__, MemoryRecord.__table__,
        BackgroundJob.__table__, OutboxMessage.__table__,
    ]
    async with engine.begin() as connection:
        await connection.run_sync(lambda sync_connection: Base.metadata.create_all(
            sync_connection, tables=tables,
        ))
    factory = async_sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(tasks, "SessionLocal", factory)
    yield factory
    await engine.dispose()


@pytest.fixture
def scope():
    return ScopeRef(MemoryScope.PROJECT, "knowledge-project-a")


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


async def stage(factory, scope, text="Django middleware request lifecycle " * 20):
    async with factory() as session:
        async with session.begin():
            source, job = await enqueue_text_ingestion(
                session, scope=scope, filename="guide.txt", media_type="text/plain",
                text=text, sha256=sha(text), size_bytes=len(text.encode("utf-8")),
            )
            return source.id, job.id if job else None, {
                "source_id": str(source.id),
                "scope_type": scope.scope.value,
                "scope_id": scope.scope_id,
            }


@pytest.mark.asyncio
async def test_ingestion_job_indexes_once_and_clears_staged_text(db_factory, scope):
    source_id, job_id, payload = await stage(db_factory, scope)
    first = await tasks.process_knowledge_ingestion(payload, str(job_id))
    second = await tasks.process_knowledge_ingestion(payload, str(job_id))

    async with db_factory() as session:
        source = await session.get(KnowledgeSource, source_id)
        chunks = list((await session.scalars(
            select(KnowledgeChunk).where(KnowledgeChunk.source_id == source_id)
        )).all())
    assert first["status"] == "indexed"
    assert first["chunk_count"] > 0
    assert second["duplicate"] is True
    assert source.parser_status == "indexed"
    assert source.pending_text is None
    assert chunks
    assert all(0 <= chunk.start_offset < chunk.end_offset for chunk in chunks)


@pytest.mark.asyncio
async def test_duplicate_submission_reuses_source_and_job(db_factory, scope):
    text = "same content for stable idempotency"
    async with db_factory() as session:
        async with session.begin():
            first_source, first_job = await enqueue_text_ingestion(
                session, scope=scope, filename="same.txt", media_type="text/plain",
                text=text, sha256=sha(text), size_bytes=len(text),
            )
            second_source, second_job = await enqueue_text_ingestion(
                session, scope=scope, filename="renamed.txt", media_type="text/plain",
                text=text, sha256=sha(text), size_bytes=len(text),
            )
    assert first_source.id == second_source.id
    assert first_job.id == second_job.id



@pytest.mark.asyncio
async def test_file_bytes_are_extracted_and_indexed_in_worker(db_factory, scope):
    content = b"Knowledge extraction happens in the background worker. " * 20
    digest = sha(content.decode("utf-8"))
    async with db_factory() as session:
        async with session.begin():
            source, job = await enqueue_file_ingestion(
                session, scope=scope, filename="guide.txt", media_type="text/plain",
                content=content, sha256=digest, size_bytes=len(content),
            )
            payload = {
                "source_id": str(source.id),
                "scope_type": scope.scope.value,
                "scope_id": scope.scope_id,
            }
            source_id, job_id = source.id, job.id

    result = await tasks.process_knowledge_ingestion(payload, str(job_id))
    async with db_factory() as session:
        source = await session.get(KnowledgeSource, source_id)
        chunks = list((await session.scalars(
            select(KnowledgeChunk).where(KnowledgeChunk.source_id == source_id)
        )).all())
    assert result["status"] == "indexed"
    assert source.pending_content is None
    assert source.pending_text is None
    assert source.source_metadata["extraction"]["warnings"] == []
    assert chunks


@pytest.mark.asyncio
async def test_unsupported_file_persists_sanitized_failure(db_factory, scope):
    content = b"not a supported binary format"
    digest = hashlib.sha256(content).hexdigest()
    async with db_factory() as session:
        async with session.begin():
            source, job = await enqueue_file_ingestion(
                session, scope=scope, filename="payload.unknown", media_type="application/octet-stream",
                content=content, sha256=digest, size_bytes=len(content),
            )
            source_id = source.id
            payload = {
                "source_id": str(source.id),
                "scope_type": scope.scope.value,
                "scope_id": scope.scope_id,
            }

    with pytest.raises(PermanentJobError):
        await tasks.process_knowledge_ingestion(payload, str(job.id))
    async with db_factory() as session:
        source = await session.get(KnowledgeSource, source_id)
    assert source.parser_status == "failed"
    assert source.parser_error == "file_extraction_failed"
    assert source.pending_content is None


@pytest.mark.asyncio
async def test_file_digest_mismatch_is_rejected_before_staging(db_factory, scope):
    content = b"source bytes"
    async with db_factory() as session:
        async with session.begin():
            with pytest.raises(ValueError, match="sha256"):
                await enqueue_file_ingestion(
                    session, scope=scope, filename="source.txt", media_type="text/plain",
                    content=content, sha256="0" * 64, size_bytes=len(content),
                )
    async with db_factory() as session:
        sources = list((await session.scalars(select(KnowledgeSource))).all())
    assert sources == []


@pytest.mark.asyncio
async def test_empty_source_is_persisted_as_empty(db_factory, scope):
    source_id, job_id, payload = await stage(db_factory, scope, "")
    result = await tasks.process_knowledge_ingestion(payload, str(job_id))
    async with db_factory() as session:
        source = await session.get(KnowledgeSource, source_id)
        chunks = list((await session.scalars(
            select(KnowledgeChunk).where(KnowledgeChunk.source_id == source_id)
        )).all())
    assert result["status"] == "empty"
    assert source.parser_status == "empty"
    assert source.pending_text is None
    assert chunks == []


@pytest.mark.asyncio
async def test_permanent_parser_failure_is_sanitized_and_retryable_by_resubmission(
    db_factory, scope, monkeypatch
):
    source_id, job_id, payload = await stage(db_factory, scope, "parser failure sample")
    def fail_chunking(*args, **kwargs):
        raise ValueError("private parser detail must not be persisted")
    monkeypatch.setattr(tasks, "chunk_text", fail_chunking)

    with pytest.raises(PermanentJobError):
        await tasks.process_knowledge_ingestion(payload, str(job_id))

    async with db_factory() as session:
        source = await session.get(KnowledgeSource, source_id)
        job = await session.get(BackgroundJob, job_id)
        assert source.parser_status == "failed"
        assert source.parser_error == "invalid_source_content"
        assert source.pending_text is None
        job.status = "failed"
        await session.commit()

    monkeypatch.undo()
    text = "parser failure sample"
    async with db_factory() as session:
        async with session.begin():
            source, job = await enqueue_text_ingestion(
                session, scope=scope, filename="retry.txt", media_type="text/plain",
                text=text, sha256=sha(text), size_bytes=len(text),
            )
            outbox = await session.scalar(
                select(OutboxMessage).where(OutboxMessage.job_id == job.id)
            )
            assert source.parser_status == "processing"
            assert job.status == "queued"
            assert job.attempts == 0
            assert outbox.published_at is None



@pytest.mark.asyncio
async def test_retryable_worker_error_preserves_staged_content(db_factory, scope, monkeypatch):
    source_id, job_id, payload = await stage(db_factory, scope, "retryable infrastructure failure")
    def fail_chunking(*args, **kwargs):
        raise RuntimeError("temporary worker fault")
    monkeypatch.setattr(tasks, "chunk_text", fail_chunking)

    with pytest.raises(RuntimeError, match="temporary worker fault"):
        await tasks.process_knowledge_ingestion(payload, str(job_id))

    async with db_factory() as session:
        source = await session.get(KnowledgeSource, source_id)
    assert source.parser_status == "processing"
    assert source.pending_text == "retryable infrastructure failure"
    assert source.parser_error is None


@pytest.mark.asyncio
async def test_cross_scope_task_payload_cannot_read_or_mutate_source(db_factory, scope):
    source_id, job_id, payload = await stage(db_factory, scope, "scoped content")
    foreign_payload = {**payload, "scope_id": "different-project"}
    result = await tasks.process_knowledge_ingestion(foreign_payload, str(job_id))
    async with db_factory() as session:
        source = await session.get(KnowledgeSource, source_id)
    assert result["status"] == "source_deleted"
    assert source.parser_status == "processing"
    assert source.pending_text == "scoped content"


@pytest.mark.asyncio
async def test_delete_while_queued_prevents_source_or_chunk_resurrection(db_factory, scope):
    source_id, job_id, payload = await stage(db_factory, scope, "deleted before worker starts")
    async with db_factory() as session:
        async with session.begin():
            deleted = await delete_source(session, scope=scope, source_id=source_id)
    result = await tasks.process_knowledge_ingestion(payload, str(job_id))
    async with db_factory() as session:
        source = await session.get(KnowledgeSource, source_id)
        chunks = list((await session.scalars(
            select(KnowledgeChunk).where(KnowledgeChunk.source_id == source_id)
        )).all())
    assert deleted is True
    assert result["status"] == "source_deleted"
    assert source is None
    assert chunks == []


@pytest.mark.asyncio
async def test_staging_rolls_back_with_job_and_outbox(db_factory, scope):
    text = "transactional staging rollback"
    async with db_factory() as session:
        with pytest.raises(RuntimeError):
            async with session.begin():
                await enqueue_text_ingestion(
                    session, scope=scope, filename="rollback.txt", media_type="text/plain",
                    text=text, sha256=sha(text), size_bytes=len(text),
                )
                raise RuntimeError("force rollback")
    async with db_factory() as session:
        sources = list((await session.scalars(select(KnowledgeSource))).all())
        jobs = list((await session.scalars(select(BackgroundJob))).all())
        outbox = list((await session.scalars(select(OutboxMessage))).all())
    assert sources == []
    assert jobs == []
    assert outbox == []

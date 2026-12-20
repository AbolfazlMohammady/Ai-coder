from __future__ import annotations

import hashlib

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.dialects.sqlite import JSON as SQLiteJSON
from sqlalchemy.dialects.sqlite import SQLiteDialect
from sqlalchemy.orm import Session
from sqlalchemy.types import Uuid as GenericUUID

from app.db import Base
from app.knowledge.models import KnowledgeChunk, KnowledgeSource
from app.knowledge.service import (
    delete_chunk,
    delete_source,
    get_chunk,
    get_source,
    ingest_text,
    lexical_search,
    list_chunks,
    list_sources,
)
from app.knowledge.types import MemoryScope, ScopeRef


class AsyncSessionFacade:
    """Small async facade over a real SQLite Session for service contract tests."""

    def __init__(self, session: Session):
        self.session = session

    def add(self, instance):
        self.session.add(instance)

    async def scalar(self, statement):
        return self.session.scalar(statement)

    async def scalars(self, statement):
        return self.session.scalars(statement)

    async def execute(self, statement):
        return self.session.execute(statement)

    async def flush(self):
        self.session.flush()

    async def delete(self, instance):
        self.session.delete(instance)

    async def rollback(self):
        self.session.rollback()


@pytest.fixture
def session():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    # Use SQLite-compatible types in this test database only. Production PostgreSQL
    # model declarations remain unchanged.
    for table in (KnowledgeSource.__table__, KnowledgeChunk.__table__):
        for column in table.columns:
            if isinstance(column.type, UUID):
                column.type = GenericUUID(as_uuid=True)
            elif isinstance(column.type, JSONB):
                column.type = SQLiteJSON()
    Base.metadata.create_all(engine)
    with Session(engine, expire_on_commit=False) as db:
        yield AsyncSessionFacade(db)
    engine.dispose()


@pytest.fixture
def scope() -> ScopeRef:
    return ScopeRef(MemoryScope.PROJECT, "memory-project-a")


def digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@pytest.mark.asyncio
async def test_ingestion_is_idempotent_and_creates_provenance(session, scope):
    body = "Django middleware handles request processing. " * 20
    kwargs = dict(
        scope=scope,
        filename="guide.txt",
        media_type="text/plain",
        text=body,
        sha256=digest(body),
        size_bytes=len(body.encode()),
        chunk_size=120,
        overlap=20,
    )
    first = await ingest_text(session, **kwargs)
    session.session.commit()
    second = await ingest_text(session, **kwargs)
    assert first.id == second.id
    source = await get_source(session, scope=scope, source_id=first.id)
    chunks = await list_chunks(session, scope=scope, source_id=first.id)
    assert source is not None
    assert source.parser_status == "indexed"
    assert chunks
    assert all(body[item.start_offset:item.end_offset] == item.content for item in chunks)


@pytest.mark.asyncio
async def test_empty_ingestion_is_explicit_and_search_ignores_empty(session, scope):
    source = await ingest_text(
        session,
        scope=scope,
        filename="empty.txt",
        media_type="text/plain",
        text="",
        sha256=digest(""),
        size_bytes=0,
    )
    session.session.commit()
    stored = await get_source(session, scope=scope, source_id=source.id)
    assert stored is not None and stored.parser_status == "empty"
    assert await lexical_search(session, scope=scope, query="anything") == []


@pytest.mark.asyncio
async def test_invalid_source_input_rejected_before_persistence(session, scope):
    with pytest.raises(ValueError, match="sha256"):
        await ingest_text(
            session,
            scope=scope,
            filename="bad.txt",
            media_type="text/plain",
            text="hello",
            sha256="bad",
            size_bytes=5,
        )
    assert await list_sources(session, scope=scope) == []


@pytest.mark.asyncio
async def test_cross_scope_lookup_and_delete_are_not_found(session, scope):
    other = ScopeRef(MemoryScope.PROJECT, "memory-project-b")
    text = "scope-protected content with unique marker"
    source = await ingest_text(
        session,
        scope=scope,
        filename="private.txt",
        media_type="text/plain",
        text=text,
        sha256=digest(text),
        size_bytes=len(text),
    )
    session.session.commit()
    chunk = (await list_chunks(session, scope=scope, source_id=source.id))[0]
    assert await get_source(session, scope=other, source_id=source.id) is None
    assert await get_chunk(session, scope=other, chunk_id=chunk.id) is None
    assert await delete_source(session, scope=other, source_id=source.id) is False
    assert await delete_chunk(session, scope=other, chunk_id=chunk.id) is False
    assert await get_source(session, scope=scope, source_id=source.id) is not None


@pytest.mark.asyncio
async def test_source_delete_removes_chunks_and_is_idempotent(session, scope):
    body = "delete derived chunks " * 30
    source = await ingest_text(
        session,
        scope=scope,
        filename="delete.txt",
        media_type="text/plain",
        text=body,
        sha256=digest(body),
        size_bytes=len(body),
        chunk_size=80,
        overlap=10,
    )
    session.session.commit()
    assert await delete_source(session, scope=scope, source_id=source.id) is True
    session.session.commit()
    assert await delete_source(session, scope=scope, source_id=source.id) is False
    assert await get_source(session, scope=scope, source_id=source.id) is None
    assert await list_chunks(session, scope=scope, source_id=source.id) == []
    assert session.session.scalars(select(KnowledgeChunk)).all() == []


@pytest.mark.asyncio
async def test_lexical_search_is_scoped_bounded_and_has_offsets(session, scope):
    content = "Django middleware request lifecycle " * 12
    other = ScopeRef(MemoryScope.PROJECT, "unrelated-project")
    source = await ingest_text(
        session,
        scope=scope,
        filename="django.txt",
        media_type="text/plain",
        text=content,
        sha256=digest(content),
        size_bytes=len(content),
    )
    foreign = "Django middleware secret"
    await ingest_text(
        session,
        scope=other,
        filename="foreign.txt",
        media_type="text/plain",
        text=foreign,
        sha256=digest(foreign),
        size_bytes=len(foreign),
    )
    session.session.commit()
    hits = await lexical_search(session, scope=scope, query="Django middleware", limit=2)
    assert hits and len(hits) <= 2
    assert all(hit["source_id"] == source.id for hit in hits)
    assert all(0 <= hit["score"] <= 1 for hit in hits)
    assert all(
        hit["start_offset"] >= 0 and hit["end_offset"] > hit["start_offset"]
        for hit in hits
    )


@pytest.mark.asyncio
async def test_chunk_delete_is_scoped(session, scope):
    body = "chunk deletion content"
    source = await ingest_text(
        session,
        scope=scope,
        filename="chunk.txt",
        media_type="text/plain",
        text=body,
        sha256=digest(body),
        size_bytes=len(body),
    )
    session.session.commit()
    chunk = (await list_chunks(session, scope=scope, source_id=source.id))[0]
    assert await delete_chunk(session, scope=scope, chunk_id=chunk.id) is True
    session.session.commit()
    assert await get_chunk(session, scope=scope, chunk_id=chunk.id) is None
    assert await list_sources(session, scope=scope, limit=1, offset=0)


@pytest.mark.asyncio
async def test_pagination_and_query_validation(session, scope):
    with pytest.raises(ValueError):
        await list_sources(session, scope=scope, limit=101)
    with pytest.raises(ValueError):
        await lexical_search(session, scope=scope, query="  ")

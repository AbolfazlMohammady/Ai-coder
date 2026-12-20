"""Scope-filtered knowledge persistence, listing and lexical retrieval.

Transaction contract: service functions flush but never commit. The API/job caller
owns the transaction (prefer ``async with session.begin()``). ScopeRef is a data
filter for local development; it is not an authorization grant.
"""
from __future__ import annotations

import math
import re
from datetime import datetime, timezone
from pathlib import PurePath
import re
import unicodedata
from uuid import UUID

from sqlalchemy import delete, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.knowledge.chunking import chunk_text
from app.knowledge.models import KnowledgeChunk, KnowledgeSource, MemoryRecord
from app.knowledge.types import (
    EmbeddingAdapter, KnowledgeContext, MemoryScope, RetrievedChunk, ScopeRef,
)

MAX_SOURCE_BYTES = 25 * 1024 * 1024
MAX_SOURCE_CHARS = 5_000_000
MAX_PAGE_SIZE = 100
MAX_RETRIEVAL_QUERY_TERMS = 24
MAX_RETRIEVAL_CANDIDATES = 1000
MAX_CONTEXT_CHUNKS = 12
MAX_CONTEXT_CHARS = 16_000
TOKEN_RE = re.compile(r"[\w]{2,}", re.UNICODE)


def _validate_pagination(*, limit: int, offset: int) -> None:
    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= MAX_PAGE_SIZE:
        raise ValueError(f"limit must be between 1 and {MAX_PAGE_SIZE}")
    if not isinstance(offset, int) or isinstance(offset, bool) or offset < 0:
        raise ValueError("offset must be a non-negative integer")


def _validate_source(*, scope: ScopeRef, filename: str, media_type: str, text: str,
                     sha256: str, size_bytes: int) -> None:
    if not isinstance(scope, ScopeRef) or not isinstance(scope.scope, MemoryScope):
        raise ValueError("A valid MemoryScope is required")
    if not isinstance(filename, str) or not filename.strip() or len(filename) > 512:
        raise ValueError("filename must contain 1 to 512 characters")
    if not isinstance(media_type, str) or not media_type.strip() or len(media_type) > 150:
        raise ValueError("media_type must contain 1 to 150 characters")
    if not isinstance(text, str) or len(text) > MAX_SOURCE_CHARS:
        raise ValueError("text must be a string no longer than 5,000,000 characters")
    if not isinstance(size_bytes, int) or isinstance(size_bytes, bool) or not 0 <= size_bytes <= MAX_SOURCE_BYTES:
        raise ValueError("size_bytes must be between 0 and 25 MiB")
    if not isinstance(sha256, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", sha256):
        raise ValueError("sha256 must be a 64-character hexadecimal digest")


async def ingest_text(
    session: AsyncSession, *, scope: ScopeRef, filename: str, media_type: str,
    text: str, sha256: str, size_bytes: int, metadata: dict | None = None,
    embedding_adapter: EmbeddingAdapter | None = None, chunk_size: int = 1200, overlap: int = 160,
) -> KnowledgeSource:
    """Idempotently create a source and chunks; caller controls commit/rollback."""
    _validate_source(scope=scope, filename=filename, media_type=media_type,
                     text=text, sha256=sha256, size_bytes=size_bytes)
    if metadata is not None and not isinstance(metadata, dict):
        raise ValueError("metadata must be an object")
    chunks = chunk_text(text, chunk_size=chunk_size, overlap=overlap)
    existing = await session.scalar(select(KnowledgeSource).where(
        KnowledgeSource.scope_type == scope.scope.value,
        KnowledgeSource.scope_id == scope.scope_id,
        KnowledgeSource.sha256 == sha256.lower(),
    ))
    if existing is not None:
        return existing

    if embedding_adapter is not None and chunks:
        vectors = await embedding_adapter.embed_documents([item.text for item in chunks])
        if len(vectors) != len(chunks):
            raise ValueError("Embedding adapter returned an unexpected number of vectors")
        if embedding_adapter.dimensions <= 0 or any(
            len(vector) != embedding_adapter.dimensions for vector in vectors
        ):
            raise ValueError("Embedding adapter returned an invalid vector dimension")
        if any(not math.isfinite(float(value)) for vector in vectors for value in vector):
            raise ValueError("Embedding adapter returned non-finite vector values")
        # No vector column/migration exists; vectors are not persisted or advertised.

    source = KnowledgeSource(
        scope_type=scope.scope.value, scope_id=scope.scope_id,
        owner_user_id=scope.owner_user_id, filename=filename.strip(),
        media_type=media_type.split(";", 1)[0].strip().lower(), size_bytes=size_bytes,
        sha256=sha256.lower(), parser_status="processing", source_metadata=metadata or {},
    )
    session.add(source)
    try:
        await session.flush()
        for item in chunks:
            session.add(KnowledgeChunk(
                source_id=source.id, scope_type=scope.scope.value, scope_id=scope.scope_id,
                chunk_index=item.index, content=item.text, start_offset=item.start_offset,
                end_offset=item.end_offset, embedding_model=None,
            ))
        source.parser_status = "indexed" if chunks else "empty"
        source.parser_error = None
        await session.flush()
    except Exception:
        await session.rollback()
        raise
    return source


async def get_source(session: AsyncSession, *, scope: ScopeRef,
                     source_id: UUID) -> KnowledgeSource | None:
    return await session.scalar(select(KnowledgeSource).where(
        KnowledgeSource.id == source_id,
        KnowledgeSource.scope_type == scope.scope.value,
        KnowledgeSource.scope_id == scope.scope_id,
    ))


async def list_sources(session: AsyncSession, *, scope: ScopeRef,
                       limit: int = 50, offset: int = 0) -> list[KnowledgeSource]:
    _validate_pagination(limit=limit, offset=offset)
    rows = await session.scalars(select(KnowledgeSource).where(
        KnowledgeSource.scope_type == scope.scope.value,
        KnowledgeSource.scope_id == scope.scope_id,
    ).order_by(KnowledgeSource.created_at.desc(), KnowledgeSource.id.desc())
      .limit(limit).offset(offset))
    return list(rows.all())


async def get_chunk(session: AsyncSession, *, scope: ScopeRef,
                    chunk_id: UUID) -> KnowledgeChunk | None:
    return await session.scalar(select(KnowledgeChunk).where(
        KnowledgeChunk.id == chunk_id,
        KnowledgeChunk.scope_type == scope.scope.value,
        KnowledgeChunk.scope_id == scope.scope_id,
    ))


async def list_chunks(session: AsyncSession, *, scope: ScopeRef, source_id: UUID,
                      limit: int = 100, offset: int = 0) -> list[KnowledgeChunk]:
    _validate_pagination(limit=limit, offset=offset)
    rows = await session.scalars(select(KnowledgeChunk).join(
        KnowledgeSource, KnowledgeSource.id == KnowledgeChunk.source_id
    ).where(
        KnowledgeChunk.source_id == source_id,
        KnowledgeChunk.scope_type == scope.scope.value,
        KnowledgeChunk.scope_id == scope.scope_id,
        KnowledgeSource.scope_type == scope.scope.value,
        KnowledgeSource.scope_id == scope.scope_id,
    ).order_by(KnowledgeChunk.chunk_index.asc(), KnowledgeChunk.id.asc())
      .limit(limit).offset(offset))
    return list(rows.all())


async def delete_chunk(session: AsyncSession, *, scope: ScopeRef,
                       chunk_id: UUID) -> bool:
    chunk = await get_chunk(session, scope=scope, chunk_id=chunk_id)
    if chunk is None:
        return False
    await session.delete(chunk)
    await session.flush()
    return True


async def delete_source(session: AsyncSession, *, scope: ScopeRef,
                        source_id: UUID) -> bool:
    source = await session.scalar(select(KnowledgeSource).where(
        KnowledgeSource.id == source_id,
        KnowledgeSource.scope_type == scope.scope.value,
        KnowledgeSource.scope_id == scope.scope_id,
    ).with_for_update())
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


def _tokens(value: str) -> list[str]:
    return TOKEN_RE.findall(value.casefold())


async def lexical_search(session: AsyncSession, *, scope: ScopeRef, query: str,
                         limit: int = 8, offset: int = 0) -> list[dict]:
    """Bounded lexical retrieval with deterministic score and source/chunk provenance.

    Score is 70% query-term coverage plus 30% capped term frequency, in [0, 1].
    This is not vector/hybrid RAG.
    """
    _validate_pagination(limit=limit, offset=offset)
    if not isinstance(query, str) or not query.strip() or len(query) > 2_000:
        raise ValueError("query must contain 1 to 2,000 characters")
    terms = list(dict.fromkeys(_tokens(query)))[:MAX_RETRIEVAL_QUERY_TERMS]
    if not terms:
        return []
    # Bound database work for local corpora. The final ranking remains exact over
    # this deterministic candidate window; large-corpus retrieval needs an index.
    predicates = [
        KnowledgeChunk.content.ilike(
            f"%{term.replace(chr(92), chr(92) * 2).replace('%', chr(92) + '%').replace('_', chr(92) + '_')}%",
            escape="\\",
        )
        for term in terms
    ]
    rows = await session.execute(select(KnowledgeChunk, KnowledgeSource).join(
        KnowledgeSource, KnowledgeSource.id == KnowledgeChunk.source_id
    ).where(
        KnowledgeChunk.scope_type == scope.scope.value,
        KnowledgeChunk.scope_id == scope.scope_id,
        KnowledgeSource.scope_type == scope.scope.value,
        KnowledgeSource.scope_id == scope.scope_id,
        KnowledgeSource.parser_status == "indexed",
        or_(*predicates),
    ).order_by(
        KnowledgeSource.created_at.desc(), KnowledgeSource.id.asc(),
        KnowledgeChunk.chunk_index.asc(), KnowledgeChunk.id.asc(),
    ).limit(MAX_RETRIEVAL_CANDIDATES))
    hits: list[dict] = []
    for chunk, source in rows.all():
        words = _tokens(chunk.content)
        frequencies = {term: words.count(term) for term in terms}
        coverage = sum(count > 0 for count in frequencies.values()) / len(terms)
        tf_score = sum(min(count, 3) for count in frequencies.values()) / (3 * len(terms))
        score = 0.7 * coverage + 0.3 * tf_score
        if score > 0:
            hits.append({
                "score": round(score, 6), "source_id": source.id, "chunk_id": chunk.id,
                "filename": source.filename, "chunk_index": chunk.chunk_index,
                "start_offset": chunk.start_offset, "end_offset": chunk.end_offset,
                "content": chunk.content,
            })
    hits.sort(key=lambda hit: (-hit["score"], str(hit["source_id"]),
                               hit["chunk_index"], str(hit["chunk_id"])))
    return hits[offset:offset + limit]


def _safe_display_filename(value: str) -> str:
    """Return display-only metadata; never expose storage paths or control chars."""
    normalized = unicodedata.normalize("NFC", value.replace("\\", "/").split("/")[-1])
    safe = "".join(char for char in normalized if char.isprintable() and unicodedata.category(char) != "Cc")
    safe = safe.strip()[:128]
    return safe or "source"


def pack_retrieval_context(
    hits: list[dict], *, query: str, max_chunks: int = 8,
    max_chars: int = 8_000,
) -> KnowledgeContext:
    """Pack ranked hits deterministically under strict character/chunk budgets.

    Content is returned as untrusted data with provenance, never promoted to
    instructions. Duplicate chunk IDs and identical normalized content are skipped.
    """
    if not isinstance(query, str) or not query.strip() or len(query) > 2_000:
        raise ValueError("query must contain 1 to 2,000 characters")
    if not isinstance(max_chunks, int) or isinstance(max_chunks, bool) or not 1 <= max_chunks <= MAX_CONTEXT_CHUNKS:
        raise ValueError(f"max_chunks must be between 1 and {MAX_CONTEXT_CHUNKS}")
    if not isinstance(max_chars, int) or isinstance(max_chars, bool) or not 1 <= max_chars <= MAX_CONTEXT_CHARS:
        raise ValueError(f"max_chars must be between 1 and {MAX_CONTEXT_CHARS}")

    packed: list[RetrievedChunk] = []
    seen_ids: set[str] = set()
    seen_content: set[str] = set()
    remaining = max_chars
    truncated = False
    for hit in hits:
        if len(packed) >= max_chunks:
            truncated = True
            break
        chunk_id = str(hit["chunk_id"])
        if chunk_id in seen_ids:
            continue
        content = str(hit["content"])
        normalized_content = " ".join(content.casefold().split())
        if not normalized_content or normalized_content in seen_content:
            continue
        if remaining <= 0:
            truncated = True
            break
        included = content[:remaining]
        was_truncated = len(included) < len(content)
        if not included:
            truncated = True
            break
        packed.append(RetrievedChunk(
            source_id=hit["source_id"],
            chunk_id=hit["chunk_id"],
            filename=_safe_display_filename(str(hit.get("filename") or "source")),
            chunk_index=int(hit["chunk_index"]),
            start_offset=int(hit["start_offset"]),
            end_offset=int(hit["end_offset"]),
            score=float(hit["score"]),
            content=included,
            content_truncated=was_truncated,
        ))
        seen_ids.add(chunk_id)
        seen_content.add(normalized_content)
        remaining -= len(included)
        if was_truncated:
            truncated = True
            break
    return KnowledgeContext(
        query=query.strip(),
        chunks=tuple(packed),
        character_count=max_chars - remaining,
        truncated=truncated,
    )


async def retrieve_context(
    session: AsyncSession, *, scope: ScopeRef, query: str,
    max_chunks: int = 8, max_chars: int = 8_000,
) -> KnowledgeContext:
    """A3-facing retrieval API; caller owns session/transaction and no commit occurs."""
    if not isinstance(max_chunks, int) or isinstance(max_chunks, bool) or not 1 <= max_chunks <= MAX_CONTEXT_CHUNKS:
        raise ValueError(f"max_chunks must be between 1 and {MAX_CONTEXT_CHUNKS}")
    candidate_limit = min(MAX_RETRIEVAL_CANDIDATES, max(max_chunks * 8, max_chunks))
    hits = await lexical_search(
        session, scope=scope, query=query, limit=candidate_limit, offset=0,
    )
    return pack_retrieval_context(
        hits, query=query, max_chunks=max_chunks, max_chars=max_chars,
    )


async def save_memory(session: AsyncSession, *, scope: ScopeRef, title: str,
                      content: str, category: str = "fact", source_refs: list | None = None,
                      confidence: float = 1.0, visibility: str = "private",
                      expires_at: datetime | None = None) -> MemoryRecord:
    if not title.strip() or not content.strip():
        raise ValueError("Memory title and content are required")
    if not 0 <= confidence <= 1:
        raise ValueError("confidence must be between zero and one")
    if visibility not in {"private", "scope"}:
        raise ValueError("visibility must be private or scope")
    record = MemoryRecord(
        scope_type=scope.scope.value, scope_id=scope.scope_id,
        owner_user_id=scope.owner_user_id, category=category, title=title.strip(),
        content=content.strip(), source_refs=source_refs or [], confidence=confidence,
        visibility=visibility, expires_at=expires_at,
    )
    session.add(record)
    await session.flush()
    return record


async def list_memories(session: AsyncSession, *, scope: ScopeRef,
                        include_expired: bool = False) -> list[MemoryRecord]:
    query = select(MemoryRecord).where(
        MemoryRecord.scope_type == scope.scope.value,
        MemoryRecord.scope_id == scope.scope_id,
    )
    if not include_expired:
        query = query.where(or_(MemoryRecord.expires_at.is_(None),
                                MemoryRecord.expires_at > datetime.now(timezone.utc)))
    rows = await session.scalars(query.order_by(
        MemoryRecord.updated_at.desc(), MemoryRecord.id.desc()))
    return list(rows.all())


async def delete_memory(session: AsyncSession, *, scope: ScopeRef,
                        memory_id: UUID) -> bool:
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

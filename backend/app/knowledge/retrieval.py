"""Scope-filtered lexical and optional embedding-based retrieval primitives."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Iterable, Sequence

TOKEN_RE = re.compile(r"[\\w]{2,}", re.UNICODE)


@dataclass(frozen=True, slots=True)
class SearchDocument:
    id: str
    scope_type: str
    scope_id: str
    text: str
    source_id: str
    metadata: dict[str, str | int | float | bool | None]
    expires_at: datetime | None = None
    embedding: Sequence[float] | None = None


@dataclass(frozen=True, slots=True)
class RetrievalHit:
    document: SearchDocument
    score: float
    lexical_score: float
    semantic_score: float | None


def tokenize(text: str) -> list[str]:
    return TOKEN_RE.findall(text.casefold())


def lexical_score(query: str, document: str) -> float:
    query_tokens = set(tokenize(query))
    doc_tokens = tokenize(document)
    if not query_tokens or not doc_tokens:
        return 0.0
    frequencies: dict[str, int] = {}
    for token in doc_tokens:
        frequencies[token] = frequencies.get(token, 0) + 1
    coverage = sum(token in frequencies for token in query_tokens) / len(query_tokens)
    tf = sum(min(frequencies.get(token, 0), 3) for token in query_tokens) / (3 * len(query_tokens))
    return min(1.0, 0.7 * coverage + 0.3 * tf)


def cosine_similarity(left: Sequence[float], right: Sequence[float]) -> float:
    if len(left) != len(right) or not left:
        raise ValueError("Embedding dimensions must be equal and non-empty")
    dot = sum(a * b for a, b in zip(left, right, strict=True))
    left_norm = math.sqrt(sum(value * value for value in left))
    right_norm = math.sqrt(sum(value * value for value in right))
    if left_norm == 0 or right_norm == 0:
        return 0.0
    return max(0.0, min(1.0, (dot / (left_norm * right_norm) + 1) / 2))


def hybrid_search(
    query: str,
    documents: Iterable[SearchDocument],
    *,
    scope_type: str,
    scope_id: str,
    query_embedding: Sequence[float] | None = None,
    limit: int = 8,
    lexical_weight: float = 0.35,
    now: datetime | None = None,
) -> list[RetrievalHit]:
    if not scope_id.strip():
        raise ValueError("scope_id is required")
    if not 1 <= limit <= 100:
        raise ValueError("limit must be between 1 and 100")
    if not 0 <= lexical_weight <= 1:
        raise ValueError("lexical_weight must be between zero and one")
    current = now or datetime.now(timezone.utc)
    hits = []
    for item in documents:
        if item.scope_type != scope_type or item.scope_id != scope_id:
            continue
        if item.expires_at is not None and item.expires_at <= current:
            continue
        lexical = lexical_score(query, item.text)
        semantic = None
        if query_embedding is not None and item.embedding is not None:
            semantic = cosine_similarity(query_embedding, item.embedding)
            score = lexical_weight * lexical + (1 - lexical_weight) * semantic
        else:
            score = lexical
        if score > 0:
            hits.append(RetrievalHit(item, score, lexical, semantic))
    return sorted(hits, key=lambda hit: (hit.score, hit.document.id), reverse=True)[:limit]


def simple_rerank(hits: list[RetrievalHit], *, query: str, limit: int = 8) -> list[RetrievalHit]:
    """Lexical tie-breaker, explicitly not a learned reranker."""
    terms = set(tokenize(query))
    return sorted(
        hits,
        key=lambda hit: (hit.score, len(terms.intersection(tokenize(hit.document.text))), hit.document.id),
        reverse=True,
    )[:limit]

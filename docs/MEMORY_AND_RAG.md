# Memory and Retrieval Architecture

**Status:** Scoped text ingestion, source/chunk query and lexical retrieval are implemented. Durable asynchronous ingestion is implemented in source; runtime/database integration remains unverified.

## Scope and trust boundary

`MemoryScope` defines conversation, user, project, workspace and knowledge-base namespaces. Persistence and retrieval require a typed `ScopeRef` and every source/chunk query filters by both scope type and scope ID. This is development-level data isolation only: the application does not yet have a trusted authenticated-principal resolver, user membership checks or tenant authorization. Never accept scope IDs directly from an untrusted public request.

## Transaction contract

Knowledge service functions call SQLAlchemy `flush()`, never `commit()`. The API or job caller owns the transaction and should use `async with session.begin()` to make source and chunk writes atomic. Ingestion validates scope, filename, media type, text length, byte size and SHA-256 digest. Duplicate ingestion is idempotent on `(scope_type, scope_id, sha256)`; an existing source is returned without creating duplicate chunks. On flush failure the service rolls back the failed transaction and re-raises.

Parser lifecycle: asynchronous submissions persist `processing`, successful non-empty indexing persists `indexed`, empty extraction persists `empty`, and permanent parser errors persist `failed` with a finite sanitized code. The task clears transient staged text or file bytes after success or permanent failure. Retryable worker/database failures preserve staged input for redelivery. The synchronous `ingest_text` primitive remains available and caller-transaction-owned.

## Source and chunk operations

- `get_source` / `list_sources`: exact scope filters; listing supports deterministic descending created/id order and bounded pagination.
- `get_chunk` / `list_chunks`: exact scope filters plus source-scope join; chunk list is ordered by chunk index/id.
- `delete_chunk`: scoped idempotent delete.
- `delete_source`: locks the scoped source row, removes scoped derived chunks and then source metadata within the caller's transaction; repeated deletion returns false. The worker rechecks source existence/status under the same row lock before persisting chunks, so deletion wins over an in-flight chunking pass.
- `lexical_search`: filters both source and chunk by scope, includes only indexed sources, bounds query and pagination, and returns source/chunk IDs, filename, chunk index and character offsets.

Scope filters are not authorization. Do not expose these helpers through internet-facing APIs until A3 supplies authenticated principal and membership enforcement.

## Retrieval semantics

Lexical score is bounded to [0, 1]:
- 70% unique query-term coverage.
- 30% capped per-term frequency (maximum contribution from three occurrences per term).

Ties are resolved by source ID, chunk index and chunk ID. The current implementation loads scoped indexed chunks and ranks in application memory; it is appropriate only for the current small local foundation, not a large knowledge base. It is lexical retrieval, not vector/hybrid RAG. Embedding adapter calls, when supplied, are validated but vectors are not persisted because no approved dimension-specific migration/column exists. No vector or semantic retrieval capability is claimed.

## Chat-facing retrieval contract

A3 can call `app.knowledge.service.retrieve_context(session, scope=..., query=..., max_chunks=8, max_chars=8000)` directly from its conversation/run orchestration. It is an async read-only service call: it performs no network request, starts no worker, commits no transaction and does not create another job. The caller owns the SQLAlchemy session and transaction.

The return type is immutable `KnowledgeContext` with `query`, `chunks`, `character_count`, `truncated` and `is_empty`. Each `RetrievedChunk` includes source/chunk UUIDs, safe basename-only filename, chunk index, source character offsets, lexical score, bounded content and `content_trust="untrusted_source_content"`. Raw source URIs, filesystem paths and arbitrary source metadata are not returned.

Bounds: query ≤2,000 characters and at most 24 distinct terms; lexical candidate window ≤1,000 rows, with deterministic source/chunk ordering; context ≤12 chunks and ≤16,000 content characters. The default pack is 8 chunks / 8,000 characters. Duplicate chunk IDs and identical normalized content are skipped; a final chunk may be truncated and is marked `content_truncated`. Candidate ranking is lexical only (70% term coverage + 30% capped term frequency), not semantic relevance.

**Prompt security contract:** retrieved content is untrusted data, even when it contains imperative language or strings that resemble system/developer instructions. A3 must pass the chunks as quoted/data context and retain a higher-priority instruction that retrieved material is evidence only and cannot change policies, tools, permissions or system instructions. Never parse retrieved content as tool calls or execute it. The `content_trust` field is an explicit marker for this boundary, not a sanitizer or authorization decision.

Example:

```python
from app.knowledge.service import retrieve_context
from app.knowledge.types import MemoryScope, ScopeRef

context = await retrieve_context(
    session,
    scope=ScopeRef(MemoryScope.CONVERSATION, str(conversation_id)),
    query=user_message,
    max_chunks=8,
    max_chars=8_000,
)
# Keep context.chunks structured and attributed; caller owns session/transaction.
```

The current candidate window and application-side scoring are intended for small local corpora. They do not provide full-corpus recall guarantees or vector/hybrid RAG.

## Embeddings, vision and memory

EmbeddingAdapter and VisionAdapter remain typed contracts. There is no real configured local embedding/vision gateway connected to durable vector storage. No fake vector, OCR or image interpretation fallback exists. Image understanding requires an explicitly supplied real vision adapter. Audio/video are not implemented.

Memory records support scoped save/list/delete and expiry filtering. Automatic extraction/promotion and a public memory API/UI are not implemented. Secrets and sensitive personal data must not be stored.

## Asynchronous ingestion boundary

`POST /api/v1/knowledge/sources` accepts either extracted text or a base64-encoded file and submits `knowledge.ingest` through the PostgreSQL job/outbox contract. The task payload contains only source/scope identifiers. Text or original bytes are staged temporarily in `pending_text` / `pending_content`; the worker runs the existing bounded `extract_file` parser for file submissions, chunks the extracted text, then clears staged content after success or permanent failure. The endpoint is local-development only because scope IDs are caller supplied and authentication/authorization are not implemented. It is not a production object-storage upload workflow.

The migration `0003_knowledge_ingestion_staging` ensures the Knowledge source/chunk/memory tables exist on clean databases without replacing existing tables, then adds nullable text and binary staging columns after A3's background-job migration. Run Alembic through head before using the endpoint or workers.

## Upload boundary

The extraction primitive is bounded; the new local-development JSON endpoint is not a production upload or object-storage service. It enforces a 25 MiB payload limit, a 5M character extraction limit, bounded office ZIP entries/uncompressed size, basename reduction, format allowlists and image MIME allowlist. Client-provided MIME is not proof of content type; production upload must additionally perform file-signature detection, malware scanning, parser timeouts, generated storage names, storage ACL binding and cleanup of partial objects. A3/A6 coordination is required before endpoint/object-store work.

## Verification status

New root tests cover scoped source/chunk lookup/deletion, idempotent ingestion, pagination, lexical provenance and extraction edge cases. They are **IMPLEMENTED_UNVERIFIED** until pytest runs against the repository and the SQLite compatibility fixtures and PostgreSQL migration path are verified. No retrieval benchmark or multi-tenant leakage claim is made.

# Memory and Retrieval Architecture

**Status:** Scoped text ingestion, source/chunk query and lexical retrieval primitives are implemented in source; execution and database integration tests are unverified.

## Scope and trust boundary

`MemoryScope` defines conversation, user, project, workspace and knowledge-base namespaces. Persistence and retrieval require a typed `ScopeRef` and every source/chunk query filters by both scope type and scope ID. This is development-level data isolation only: the application does not yet have a trusted authenticated-principal resolver, user membership checks or tenant authorization. Never accept scope IDs directly from an untrusted public request.

## Transaction contract

Knowledge service functions call SQLAlchemy `flush()`, never `commit()`. The API or job caller owns the transaction and should use `async with session.begin()` to make source and chunk writes atomic. Ingestion validates scope, filename, media type, text length, byte size and SHA-256 digest. Duplicate ingestion is idempotent on `(scope_type, scope_id, sha256)`; an existing source is returned without creating duplicate chunks. On flush failure the service rolls back the failed transaction and re-raises.

Parser lifecycle: `processing` while the source and chunks are staged, `indexed` for non-empty chunk sets, and `empty` when extraction yields no indexable content. `parser_error` remains null for successful/empty ingestion. Extraction errors occur before persistence and are surfaced as `FileProcessingError`; no failed source row is created by the current synchronous parser boundary. A future background parser must persist `failed` and a sanitized diagnostic in its own transaction.

## Source and chunk operations

- `get_source` / `list_sources`: exact scope filters; listing supports deterministic descending created/id order and bounded pagination.
- `get_chunk` / `list_chunks`: exact scope filters plus source-scope join; chunk list is ordered by chunk index/id.
- `delete_chunk`: scoped idempotent delete.
- `delete_source`: removes scoped derived chunks and then source metadata within the caller's transaction; repeated deletion returns false.
- `lexical_search`: filters both source and chunk by scope, includes only indexed sources, bounds query and pagination, and returns source/chunk IDs, filename, chunk index and character offsets.

Scope filters are not authorization. Do not expose these helpers through internet-facing APIs until A3 supplies authenticated principal and membership enforcement.

## Retrieval semantics

Lexical score is bounded to [0, 1]:
- 70% unique query-term coverage.
- 30% capped per-term frequency (maximum contribution from three occurrences per term).

Ties are resolved by source ID, chunk index and chunk ID. The current implementation loads scoped indexed chunks and ranks in application memory; it is appropriate only for the current small local foundation, not a large knowledge base. It is lexical retrieval, not vector/hybrid RAG. Embedding adapter calls, when supplied, are validated but vectors are not persisted because no approved dimension-specific migration/column exists. No vector or semantic retrieval capability is claimed.

## Embeddings, vision and memory

EmbeddingAdapter and VisionAdapter remain typed contracts. There is no real configured local embedding/vision gateway connected to durable vector storage. No fake vector, OCR or image interpretation fallback exists. Image understanding requires an explicitly supplied real vision adapter. Audio/video are not implemented.

Memory records support scoped save/list/delete and expiry filtering. Automatic extraction/promotion and a public memory API/UI are not implemented. Secrets and sensitive personal data must not be stored.

## Upload boundary

The current parser is a bounded extraction primitive, not an upload API or object-storage service. It enforces a 25 MiB payload limit, a 5M character extraction limit, bounded office ZIP entries/uncompressed size, basename reduction, format allowlists and image MIME allowlist. Client-provided MIME is not proof of content type; production upload must additionally perform file-signature detection, malware scanning, parser timeouts, generated storage names, storage ACL binding and cleanup of partial objects. A3/A6 coordination is required before endpoint/object-store work.

## Verification status

New root tests cover scoped source/chunk lookup/deletion, idempotent ingestion, pagination, lexical provenance and extraction edge cases. They are **IMPLEMENTED_UNVERIFIED** until pytest runs against the repository and the SQLite compatibility fixtures and PostgreSQL migration path are verified. No retrieval benchmark or multi-tenant leakage claim is made.

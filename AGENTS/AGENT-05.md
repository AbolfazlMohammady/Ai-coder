# Agent 05 — Memory / Knowledge / Multimodal

**Role:** Project/user memory, RAG, documents, files and vision inputs  
**Previous milestone:** Knowledge package, SQLAlchemy models, extraction, chunking, retrieval helpers and unit test files delivered (reported; source paths exist).  
**Current cycle:** CYCLE-02 — Complete Safe Text Ingestion and Retrieval Foundation  
**Status:** IN_PROGRESS

## Findings
- `backend/app/knowledge/models.py` defines KnowledgeSource, KnowledgeChunk and MemoryRecord with scope fields.
- `service.ingest_text` writes source/chunks and calls embedding adapter if configured, but returned vectors are not persisted.
- No pgvector migration/column/index is present.
- `delete_source` deletes chunks and source within caller transaction; transaction commit behavior belongs to API/service caller.
- Scope type/ID filters exist, but authenticated Workspace ownership and authorization are not present.
- API upload routes/background ingestion and actual Vision/Embedding runtime endpoints were not found in inspected code.

## CYCLE-02 tasks
1. Inspect and run (where possible) existing extraction/chunking/retrieval tests; add edge cases under `tests/memory/` and `tests/files/`.
2. Make text ingestion transaction-safe: validate scope/input, create source/chunks, make commit/rollback policy explicit, correct parser status/error lifecycle and idempotent source handling.
3. Implement scope-checked list/get/delete operations for sources and chunks, ensuring delete removes all derived records. Add tests proving cross-scope access is denied.
4. Implement a usable lexical retrieval API/service with deterministic ordering, bounded result count and source/chunk provenance. Do not call it vector/hybrid RAG while embeddings are not persisted.
5. Define safe upload boundary/API contract but coordinate with A6/A3 before adding endpoint or object storage. Do not trust filename/MIME supplied by client.
6. Keep EmbeddingAdapter and VisionAdapter as contracts only until A2 Model Gateway has real capability support. Clearly label unsupported mode; no fake vectors or image interpretation.
7. Wait for A3 identity/migration contract before claiming tenant security. Use an explicit internal scope type now and document that it is not an authorization boundary.

## Acceptance criteria
- Text source and chunks persist and can be retrieved/deleted by same scope.
- Cross-scope source/memory lookup returns not found/denied.
- Empty/bad extraction produces explicit status and safe error.
- Lexical retrieval returns source ID, chunk ID, offsets and bounded scores.
- No embeddings/vision feature is marked implemented without real local model and persistence.

Main only; no branches/worktrees/PR/force-push/destructive reset. Tests under tests/memory and tests/files. Preserve unrelated changes. Commit only if owner authorizes.
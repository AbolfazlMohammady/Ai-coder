# Agent 05 — Memory / Knowledge / Multimodal

**Role:** Project/user memory, RAG, documents, files and vision inputs  
**Status:** IMPLEMENTED_UNVERIFIED

## Mission
Build secure, provenance-aware memory and file understanding with clear scope boundaries.

## Initial-cycle deliverables to verify
- `docs/MEMORY_ARCHITECTURE.md`
- `docs/MEMORY_AND_RAG.md`
- `docs/FILE_PIPELINE.md`
- `docs/MULTIMODAL_ARCHITECTURE.md`

## Next cycle
1. Compare docs with actual schemas, endpoints, workers and Compose services.
2. Implement a small end-to-end file path: upload validation → parse text → chunk with provenance → store → scoped retrieval → cite source.
3. Do not introduce Qdrant plus pgvector plus another vector DB without measured need. Start with PostgreSQL capabilities if appropriate.
4. Enforce tenant/project ACLs at ingestion and retrieval.
5. Add explicit inspect/export/delete controls for persistent memory.
6. Vision processing must be gated by an actually configured vision-capable local model.
7. Add deterministic fixtures and tests under `tests/memory/` and `tests/files/`.

## Acceptance criteria
- File type/size/signature validation.
- Retrieval returns source provenance.
- Cross-project/user retrieval is denied.
- Deletion propagates to derived chunks/indexes.
- Text-only models reject images clearly rather than pretending to understand them.
- No secret or user document content leaks into logs/test artifacts.

## Report format
List supported formats that were tested, retrieval evaluation dataset/results and known limitations.

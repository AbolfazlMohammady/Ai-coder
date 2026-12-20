# Agent 05 — Memory / Knowledge / Multimodal

**Role:** Project/user memory, RAG, documents, files and vision inputs  
**Current cycle:** CYCLE-02 — Final Integration & Acceptance  
**Status:** IMPLEMENTED_UNVERIFIED

## Delivered implementation

- Validated text ingestion inputs: MemoryScope/ScopeRef, filename, media type, text length, byte size and SHA-256 digest.
- Idempotent source handling using `(scope_type, scope_id, sha256)`; repeated source ingestion returns the existing source without duplicating chunks.
- Explicit transaction ownership: service flushes but does not commit; caller owns commit/rollback. A failed flush rolls back and is re-raised.
- Parser status is `processing` during the write, then `indexed` for chunked content or `empty` for empty extraction. Parser error remains null for these successful states. Extraction errors are typed and occur before persistence.
- Scoped source/chunk operations: get/list source, get/list chunk, delete chunk, delete source. Pagination is bounded; order is deterministic.
- Scoped lexical retrieval filters both source and chunks, scores by 70% term coverage + 30% capped term frequency, has stable tie-breaking, bounded result count, and returns source/chunk identifiers and offsets.
- Source deletion removes derived chunks in the same caller-owned transaction and is idempotent.
- Added domain and extraction edge tests under root `tests/memory/` and `tests/files/`.
- Updated `docs/MEMORY_AND_RAG.md` and `docs/FILE_PIPELINE.md` with transaction, scope, retrieval and upload boundary details.

## Files changed by Agent 05

- `backend/app/knowledge/service.py`
- `backend/app/knowledge/extraction.py` (Windows path normalization and real document separators)
- `backend/app/knowledge/chunking.py` (real newline-aware boundaries)
- `tests/memory/test_knowledge_service.py`
- `tests/files/test_extraction_edge_cases.py`
- `docs/MEMORY_AND_RAG.md`
- `docs/FILE_PIPELINE.md`
- `AGENTS/AGENT-05.md`
- `AGENTS/STATUS.md`

No files deleted. No Agent 04 frontend/Figma, A2 inference, A3 runtime/migration or A6 Compose implementation files were intentionally modified.

## Remaining limitations / coordination

- ScopeRef is a development-level data filter, not an authenticated user/workspace authorization boundary. Wait for A3 identity and membership ACL integration before exposing project/workspace memory publicly.
- No pgvector migration or vector column exists. Embedding adapter output is not persisted; no vector/hybrid RAG is claimed.
- Vision adapter is a contract; no configured local vision model is integrated. OCR, audio and video are not implemented.
- Extraction is a parser primitive, not an upload endpoint or object-storage workflow. Magic-byte validation, malware scanning, parser timeouts, storage ACLs, server-generated object keys and partial-upload cleanup remain required before public upload.
- Failed extraction raises FileProcessingError before persistence. A future background parser must persist a sanitized `failed` status in a dedicated transaction.
- Lexical retrieval currently ranks scoped rows in application memory; it is intended for small local datasets, not large-scale corpus search.
- A3 owns migration and identity; no database schema change was made by A5. A6 owns Compose and test harness. A2 owns actual local model/vision/embedding runtime capability.

## Verification evidence

- GitHub source/tree reads: performed against `main`; latest main HEAD was re-read after each write.
- Commands actually executed: `python -m pytest --version` (exit 0; pytest 9.0.2 available), `python -m ruff --version` (exit 1; Ruff module absent), `git status --short --branch` (exit 128; current directory is not a git repository), `git log -1 --oneline` (exit 128; current directory is not a git repository), `git clone --branch main --single-branch https://github.com/AbolfazlMohammady/Ai-coder.git /tmp/ai-coder` (exit 128; DNS could not resolve github.com). `pytest` suite itself was not run. This environment has no checkout and `git clone https://github.com/AbolfazlMohammady/Ai-coder.git` failed with DNS resolution error.
- GitHub Actions workflow runs and commit statuses for the inspected main HEAD: none returned. No workflow test result is available.
- Tests added: **IMPLEMENTED_UNVERIFIED**. No pytest test is marked TESTED_PASS.
- Windows + Docker Desktop acceptance: BLOCKED pending owner/A6 run.

## CYCLE-02 acceptance status

| Criterion | Status |
|---|---|
| Input and scope validation | IMPLEMENTED_UNVERIFIED |
| Idempotent ingestion | IMPLEMENTED_UNVERIFIED |
| Caller-owned transaction contract | IMPLEMENTED_UNVERIFIED |
| Same-scope source/chunk list/get/delete | IMPLEMENTED_UNVERIFIED |
| Cross-scope lookup/delete returns not found | IMPLEMENTED_UNVERIFIED |
| Source delete removes derived chunks | IMPLEMENTED_UNVERIFIED |
| Deterministic lexical retrieval with provenance | IMPLEMENTED_UNVERIFIED |
| File extraction edge cases | IMPLEMENTED_UNVERIFIED |
| Authenticated tenant/workspace authorization | BLOCKED — A3 identity/ACL absent |
| Persisted embeddings / vector RAG | NOT_IMPLEMENTED |
| Real model-backed vision / OCR | NOT_IMPLEMENTED |
| Public upload API / object storage | NOT_IMPLEMENTED |

**Latest Agent 05 implementation commit:** `9fe24265d82522b4bf127c565813cd98cadf402c`  
**Latest Agent 05 parser/chunker fix commit:** `11ac456cfa237a83c65033de626f24dc0b20351a`  
**Latest Agent 05 ledger/status commits:** `97d0ee4d40b97229c65cc048c6ea847424d2aca2`, `06fec0b92ac3a81328a2ac6785e3dac938948b8e`  
**Latest Agent 05 tests/docs commits:** `c666b7e20e2ba90383dfd4bc18e56f94e06c73b8`, `6292963e1bc58e81c5f0836fc6c41f44380752cb`, `e23379fa96702049c669117e2f5a99efcce8c591`, `a0125bd929178221170aff0361217734ca57ca5b`, `fd90cc41e1943d5ff6811961486e63bebaf7d84f`, `99d32e0e3e62bf62d9a9ef39275f4aeec4434be5`, `7ceff12e680547a7b918b13f5b9a49f15e35f93d`, `01b05d56fa813bbe18ddceb04ffd7c7a56fd4ea7`, `4d6dc674431b6babfef928dba061c07c2c86d6cd`.

---

# CYCLE-03 — Knowledge Background Processing

**Status:** BLOCKED — waiting for Agent 01 architecture contract and Agent 03 Celery implementation.

## Readiness review (2026-12-20)

- Current remote `main` HEAD at review: `35273e64a2d0f8e93d72dd938fa7dc61eb62681e`.
- Agent 01's Redis/Celery/background ownership ADR and shared task interface are not present in the current repository tree.
- `AGENTS/AGENT-03.md` still describes CYCLE-02 durable AgentRun work; it does not define a Celery app, task registry, retry/deadline contract, or task submission/status API.
- No Celery/Redis task implementation or knowledge processing task exists in the current source tree.
- Existing PostgreSQL-backed AgentRun worker must remain separate; Agent 05 will not enqueue knowledge work through AgentRun or move AgentRun execution to Celery.
- No production code was changed for CYCLE-03 before upstream contracts were available.

## Agent 05 implementation plan after A1/A3 handoff

1. Consume only the task submission/result interface documented by A1 and implemented by A3; do not instantiate Celery or Redis from the knowledge domain.
2. Keep extraction/chunking/persistence orchestration in a knowledge-owned application service/task handler, with task wrapper thin and serializable.
3. Persist `processing`, `indexed`, `empty` and sanitized `failed` lifecycle states using short DB transactions. Never keep a DB session/transaction open during file extraction.
4. Make submission idempotent using the existing scoped source digest and a stable task idempotency key; define duplicate behavior with A3's task contract.
5. On retry, re-read source state and avoid duplicate chunks; use explicit terminal/retryable error classification and never persist raw exception text or secrets.
6. Define deletion-while-processing behavior with a state/version guard so a stale worker cannot recreate deleted chunks.
7. Preserve existing ScopeRef filters and offsets; they remain data filters, not authenticated tenant authorization.
8. Add root `tests/memory/` coverage for task success, duplicate submission, retry, parser failure, rollback, empty extraction, cross-scope access and deletion races.
9. Verify worker integration using A3's real test harness and A6's opt-in workers profile. Do not claim TESTED_PASS before execution.

## Handoff required before implementation

Agent 01 must publish the ADR and task/observability contracts. Agent 03 must publish the actual Celery app/task interface, serialization/retry/deadline semantics, and integration tests. Agent 06 must provide the opt-in workers profile and test entry point. Until those are present, this assignment remains BLOCKED by sequencing rather than by a knowledge-code defect.

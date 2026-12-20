# Agent 05 — Memory / Knowledge / Multimodal

**Role:** Project/user memory, RAG, documents, files and vision inputs  
**Previous cycle:** CYCLE-02 — Final Integration & Acceptance
**Previous cycle:** CYCLE-03 — Knowledge Background Processing
**Current cycle:** CYCLE-04 — Knowledge-Aware Retrieval  
**Status:** IN_PROGRESS — CYCLE-04 retrieval contract and bounded context packer committed; regression verification pending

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

**Status:** IMPLEMENTED_UNVERIFIED — source, migration, API and tests committed; pytest/PostgreSQL/Redis/Celery/Compose execution not available in this environment.

## Delivered

- Added `POST /api/v1/knowledge/sources` for local-development submission of extracted text or base64-encoded original file bytes. It creates a scoped Knowledge source and a durable `knowledge.ingest` job in the caller's PostgreSQL transaction.
- Added `backend/app/knowledge/jobs.py`: stages bounded extracted text or file bytes in PostgreSQL, submits only stable source/scope identifiers to the generic jobs API, derives a stable idempotency key from scope + SHA-256, handles concurrent source creation with a savepoint, and re-arms terminal failed/expired jobs on an explicit resubmission.
- Added `backend/app/knowledge/tasks.py`: registers the A5-owned async handler with `register_handler("knowledge.ingest", ...)`. The handler does not import or configure Celery/Redis. It reloads source data using the exact scope, chunks outside DB transactions, then rechecks and persists under a row lock.
- Added nullable `KnowledgeSource.pending_text` and `pending_content` staging fields and additive migration `0003_knowledge_ingestion_staging`. The worker runs the existing bounded `extract_file` pipeline for file submissions. Staged text/bytes are cleared after indexed/empty completion or permanent parser failure.
- Persisted parser lifecycle: `processing`, `indexed`, `empty`, and sanitized `failed`. Retryable infrastructure failures preserve staged input for at-least-once delivery.
- Duplicate deliveries are safe: terminal source states return without recreating chunks. Chunk persistence is one transaction; existing derived chunks are replaced atomically.
- Deletion is serialized with worker finalization. A worker rechecks source existence/status/digest under a row lock before writing chunks, so a deletion or source replacement cannot be undone by stale work.
- Scope mismatches cannot read or mutate a source. ScopeRef remains a data filter, not an authorization grant.
- Added root tests in `tests/memory/test_knowledge_background_jobs.py` for successful indexing, duplicate submission/delivery, empty extraction, sanitized parser failure, explicit retry re-arming, cross-scope isolation, deletion-before-worker and transaction rollback.
- Updated `docs/MEMORY_AND_RAG.md`, `docs/FILE_PIPELINE.md` and `docs/BACKGROUND_JOBS.md`.

## Important boundary

The new endpoint accepts either extracted text or base64-encoded file bytes. Original file bytes are staged temporarily in PostgreSQL (up to 25 MiB) and passed to the existing bounded extraction pipeline by the worker; text staging retains the existing 5,000,000-character limit. This is not a production object-storage workflow: authentication, trusted scope authorization, malware/signature scanning and storage ACLs remain absent. This endpoint and job APIs remain local-development only because authentication and trusted scope authorization are not implemented. Do not expose them to untrusted networks.

No Celery app, Redis configuration, task dispatcher, generic job status API, AgentRun worker, Compose profile, frontend or A6-owned file was modified by A5. The handler uses A3's published registry contract and is imported lazily by the generic task wrapper. The task runs the existing `extract_file` parser on staged bytes outside DB transactions, then chunks and persists provenance offsets atomically.

## Files changed in CYCLE-03

- `backend/app/knowledge/jobs.py` (new)
- `backend/app/knowledge/tasks.py` (new)
- `backend/app/knowledge/models.py`
- `backend/app/knowledge/service.py` (source row lock during deletion)
- `backend/app/routers/knowledge.py` (new)
- `backend/app/main.py` (mount Knowledge router)
- `backend/migrations/versions/0003_knowledge_ingestion_staging.py` (new)
- `tests/memory/test_knowledge_background_jobs.py` (new)
- `docs/MEMORY_AND_RAG.md`
- `docs/FILE_PIPELINE.md`
- `docs/BACKGROUND_JOBS.md`
- `AGENTS/AGENT-05.md`

## Verification evidence

- GitHub main source reads and writes completed. Current source is committed directly to `main`.
- A local clone attempt failed because this environment could not resolve `github.com`; there is no local working tree to execute the repository's tests.
- The new pytest module, existing Knowledge tests, Ruff, Alembic upgrade, PostgreSQL transaction/locking behavior, Redis broker delivery, Celery worker execution and Docker Compose profile were **NOT RUN**.
- Therefore all CYCLE-03 criteria below remain `IMPLEMENTED_UNVERIFIED`, not `TESTED_PASS`.
- A6's opt-in worker profile and canonical Windows runner remain external runtime acceptance steps; no claim is made that the task executes in Docker yet.

## CYCLE-03 acceptance status

| Criterion | Status |
|---|---|
| A5-owned `knowledge.ingest` handler registered through generic A3 registry | IMPLEMENTED_UNVERIFIED |
| Stable JSON-only source/scope payload; no file bytes or raw text in broker payload | IMPLEMENTED_UNVERIFIED |
| Durable staged text and task/outbox created in caller transaction | IMPLEMENTED_UNVERIFIED |
| Scoped source reload and cross-scope isolation | IMPLEMENTED_UNVERIFIED |
| Duplicate submission and at-least-once delivery idempotency | IMPLEMENTED_UNVERIFIED |
| `processing` / `indexed` / `empty` / sanitized `failed` lifecycle | IMPLEMENTED_UNVERIFIED |
| Retryable infrastructure failures preserve staged input | IMPLEMENTED_UNVERIFIED |
| Explicit resubmission re-arms failed/expired job | IMPLEMENTED_UNVERIFIED |
| Atomic chunk persistence and source provenance offsets | IMPLEMENTED_UNVERIFIED |
| Delete-while-processing cannot resurrect source/chunks | IMPLEMENTED_UNVERIFIED |
| Migration upgrade against PostgreSQL and existing data | NOT RUN |
| Redis/Celery delivery, restart and retry integration | NOT RUN |
| Windows Docker Desktop opt-in worker profile | NOT RUN |
| Authenticated tenant/workspace authorization | NOT IMPLEMENTED |

## CYCLE-03 commit references

- `4a856560d268038875aea8478b065a7ff9f1e380` — Knowledge staging/submission service
- `f959a3599f3f76751ad4f7afabf26f1ff4b30f87` — Knowledge task handler
- `b173c7beda20efdcf032aec5271eef175b589cbd` — staging migration
- `593f9fe675c45dc59aa86b6e649daf32a94e1436` — Knowledge source model
- `a4c28f7f611597d1039ecea665bb577507bfaa84` — deletion lock
- `f018e02517c507ecc64a75f85aca59e1867b0b55` — Knowledge API route
- `f6dcd1ccbba57f7cefe49823db552400981667ed` — route registration
- `6a437f1ed6bfd9141c9bcaa9467456748417d19a` — async ingestion tests
- `74d4ec30c37249316559c57d7d16f2ffaa44ff2a` — terminal-job retry re-arming
- `5c96767ae979225ba4448857b145fcedf68ded79` — concurrent source staging
- `5a78983d658ef4df7f7d3e70a4130582d02308c6` — bounded metadata validation
- `a40d2e7639aecba8f66fbfea5a00b953184b4c35` — binary staging model
- `5e691e1259c9dacfbdeabb9dc83c7f5da95fed72` — binary staging migration
- `eb6a5416ccb4d2736df7ee2d1fc7fb06c895c6de` — file staging and shared job submission
- `3cece3eee5e755b3609e4a42ff04b77b224f6ccf` — background file extraction/chunking
- `14f2c2cf937e92dc77a34c8b99462f95a1fdd7be` — base64 file ingestion API
- `2bf022f04aaeb6b80969b8e8c0ed78d2a7d2e873` — extraction success/failure tests
- `cd3e71c337b7d62394fdf2b49606eb7cdf748410` — retryable failure preservation test
- `5f5323ec3d6d9868d3e226599b586ff5bab6bfe3` — clean-database Knowledge schema bootstrap
- `d4753fba728e6ec2caed893a10d7e7a811b75090` — SQLite fixture includes MemoryRecord types
- `ee4f0566a7a61248ff95543cd8c0159e39d01ad4` — existing Knowledge service fixture isolation
- `1d11b216ab8de2675f2f00b84c65e4bc12c283cf` — async test fixture isolation
- `30840d854718ca24164791b8dc19a099237aeb7e` — existing test fixture isolation
- `88539bf963a8bf742778023dae92a3e5c24c0f1a` — background migration documentation
- `8cb1e4984adbbda264d47b24270b2777e6f9d120` — Knowledge migration documentation
- `6b3b1213d61b6ae4d806461cf56d73f5e1278fed` — A5 ledger reconciliation
- `2e91c2de36c36ca9048ce7a17da6e41bc3878768` — memory/RAG docs
- `0bd56143ddb2c28beb6eef69ff11b815f8ec3399` — file pipeline docs
- `fd5e00d572e56beb19edd2adf7b619beeb55170c` — background jobs docs



# CYCLE-04 — Knowledge-Aware Retrieval

**Status:** IMPLEMENTED_UNVERIFIED — retrieval/context source and tests committed; project test execution and A3 chat integration are pending.

## Delivered

- Added immutable typed contracts `KnowledgeContext` and `RetrievedChunk` in `backend/app/knowledge/types.py`. Each chunk carries source/chunk IDs, safe display filename, chunk index, offsets, lexical score, bounded content, truncation state and explicit `untrusted_source_content` marker.
- Added an A3-facing read-only `retrieve_context(session, scope, query, max_chunks, max_chars)` service in `backend/app/knowledge/service.py`. It reuses existing scoped lexical retrieval; no hidden commit, network call, provider dependency or second worker.
- Bounded lexical database candidates with scope/status predicates, a deterministic candidate order and a 1,000-row cap. Query length remains capped at 2,000 characters and terms at 24. Existing score remains 70% term coverage + 30% capped term frequency.
- Added deterministic context packing with a maximum of 12 chunks / 16,000 content characters (default 8 / 8,000), duplicate chunk/content suppression, safe basename-only filename display, explicit truncation flags and provenance.
- Retrieved content is labelled untrusted; documentation tells A3 to pass it as data/evidence, never as instructions or tool calls. No raw source URI, storage path or arbitrary source metadata is exposed by the context contract.
- Added tests in `tests/memory/test_knowledge_service.py` for context bounds, duplicate suppression, path-safe display metadata, scope-filtered provenance, trust marker and invalid budgets.
- Published the exact service signature, transaction ownership, bounds and prompt-injection trust boundary in `docs/MEMORY_AND_RAG.md`.

## A3 integration handoff

A3 can import `retrieve_context` and `ScopeRef` / `MemoryScope` directly. For a conversation scope, use `ScopeRef(MemoryScope.CONVERSATION, str(conversation_id))` only after confirming the product's source-ingestion scope convention. The function expects the caller's existing `AsyncSession`; it performs a bounded read and does not commit. The returned chunks are structured untrusted evidence. A3 must retain a higher-priority system/developer instruction that retrieved material cannot alter policy, permissions or tool behavior.

**Chat integration is not claimed.** The current conversation route has not yet been changed to call retrieval. Until A3 integrates and tests it, the UI/chat does not use Knowledge context.

## Remaining limits

- Retrieval remains lexical, not vector/hybrid RAG. No embeddings are persisted or queried.
- Candidate search is capped to the deterministic newest-source window of 1,000 matching chunks; this is for small local corpora and is not a full-corpus recall guarantee.
- ScopeRef is a data filter, not authorization. The current conversation route and ingestion endpoints are local-development only.
- Prompt-injection resistance is an orchestration contract, not a claim that arbitrary retrieved text is sanitized or harmless.
- OCR, audio/video and real vision inference remain unsupported.
- A3 chat integration and owner-visible chat evidence are pending.
- No local checkout is available in this execution environment. Pytest, Ruff, PostgreSQL, Celery, Redis, Docker Desktop and browser checks were not run. Do not mark the new tests TESTED_PASS.

## Files changed in CYCLE-04

- `backend/app/knowledge/types.py`
- `backend/app/knowledge/service.py`
- `tests/memory/test_knowledge_service.py`
- `docs/MEMORY_AND_RAG.md`
- `AGENTS/AGENT-05.md`

## Verification

- GitHub main source reads/writes only; local working-tree status is unknown.
- New and existing Knowledge tests: NOT RUN.
- Ruff/type checks: NOT RUN.
- A3 chat integration: NOT IMPLEMENTED by A5.
- Current acceptance status: IMPLEMENTED_UNVERIFIED.

## CYCLE-04 commit references

- `e533a8e89b01d95c48b036b9930c67c9569b3f79` — typed retrieval context contract
- `9d904608bf31eb31d0389c40daf9c4d4b9940cf1` — bounded lexical search and context packer
- `d07b413acd7d4bf9f2e369da72ec83cc2a8a848a` — lexical candidate matching refactor
- `bfeb8bf95178152d9930e28282be98fa275c2a39` — untrusted content marker
- `8eb7f838a02966fd330d67da8ba302cd446defa6` — retrieval/context regression tests
- `3bfc2debf9ae4847d5b9f174ae69449afb801138` — A3 retrieval contract documentation


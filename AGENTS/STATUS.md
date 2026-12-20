# AI-Coder Agent Status

**Reviewed:** 2026-12-20  
**Branch:** `main`  
**Latest GitHub commit observed during review:** `baaec65561fac75be793c18358cc4e5ceb28c0da`  
**Target runtime:** Owner's Windows PC + Docker Desktop. No remote server is currently available.

## Initial six-agent reports — assessed against current repository

| Agent | Reported delivery | Current assessment |
|---|---|---|
| A1 CTO | Architecture, OSS evaluation, model strategy, roadmap, decisions | Docs exist on main. Architecture research delivered; traceability against source is still required. |
| A2 Model | Local inference hardening, bounded adapter, SSE errors and manifest/tests | Source implemented; provider tests added under `tests/model/`. `IMPLEMENTED_UNVERIFIED`: no local pytest/Ruff/Docker execution available. Real GGUF load and hardware measurements remain unverified. |
| A3 Backend | Agent runtime/tool/MCP/skills/memory architecture docs | Docs exist. Durable AgentRun worker/checkpoint/approval/Tool Registry/MCP execution not found in inspected code. create_all still runs on startup; no Alembic observed. |
| A4 Frontend | React chat shell redesign and docs | App.tsx and design docs exist. Build/browser and Figma visual review have not been independently executed. |
| A5 Memory | Knowledge package, SQLAlchemy models, extraction, chunking, retrieval and tests | Package and test files exist. Embeddings are validated but not persisted; no vector migration/index; no authenticated Workspace ACL or upload API. |
| A6 DevOps/QA | Security/deployment/testing docs and review | Docs exist; no verified Docker Desktop build/test. Canonical tests/run-tests.ps1 is next task. |

## Direct code findings

1. Compose has PostgreSQL, API and web in the default service graph. llama.cpp is under the `cpu` profile, so it must be explicitly enabled. Default MODEL_FILE is a placeholder.
2. `.env.example` points to a local OpenAI-compatible endpoint (`http://llama-cpp:8080/v1`) and local bearer placeholder. This is a protocol, not a cloud provider requirement. Never silently route to hosted services.
3. `backend/app/main.py` runs `Base.metadata.create_all` at startup. Replace with Alembic before expanding production schema.
4. Conversation/message models have no user/workspace owner. Authentication and tenant isolation are absent.
5. Inspected provider is text-only; tool calls, multimodal parts, capability negotiation and cancellation are not implemented.
6. Knowledge embedding vectors are checked in memory but not stored. There is no pgvector migration/index. Lexical retrieval and chunking are not complete RAG.
7. No actual Docker build, model load, browser test, pytest or npm build result was provided.

## Next implementation cycle — active assignments

| Agent | Cycle task | Status |
|---|---|---|
| A1 CTO | Code/document traceability matrix; reconcile architecture with Compose; define local-PC resource envelope | IN_PROGRESS |
| A2 Model | Lightweight no-download local inference setup; correct CPU profile flow; deterministic mock + real-model smoke path | IN_PROGRESS |
| A3 Backend | Alembic + minimal durable AgentRun vertical slice: persistent events, worker, replay/cancel; mock tool only | IN_PROGRESS |
| A4 Frontend | Claude-inspired chat UX against real APIs; editable Figma design system/screens and actual links | IN_PROGRESS |
| A5 Memory | Safe ingestion transaction; source/chunk query/delete; explicit status/error handling; defer embeddings until vector migration | IN_PROGRESS |
| A6 DevOps/QA | Create tests/run-tests.ps1, standardized test results, Docker Desktop CPU-profile smoke suite | IN_PROGRESS |

## Shared acceptance gates

- [ ] Clean clone works on Windows 11 + Docker Desktop.
- [ ] App starts without commercial API key.
- [ ] Default development profile is resource-light and downloads no model weights automatically.
- [ ] Local inference works with a model artifact explicitly supplied by the owner.
- [ ] Alembic replaces production startup create_all.
- [ ] Auth and workspace isolation exist before exposing user/project memory.
- [ ] Durable agent task survives browser disconnect, replays events and cancels safely.
- [ ] Frontend build and browser review are complete.
- [ ] Knowledge data is persisted and scoped; embeddings are not claimed until stored/retrieved.
- [ ] One PowerShell test command captures exact exit codes and outputs.
- [ ] All changes are on `main`; no PR/branch/worktree/force-push.
- [ ] No tests are claimed as passed without actual execution evidence.

Status definitions: `NOT_STARTED`, `IN_PROGRESS`, `IMPLEMENTED_UNVERIFIED`, `TESTED_PASS`, `BLOCKED`, `DONE`.
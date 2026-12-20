# CYCLE-02 — Code-to-Architecture Traceability

**Review date:** 2026-12-20
**Repository:** AbolfazlMohammady/Ai-coder
**Source baseline:** main at 8cfd902516805f98c932683c4116cfe018606b7e
**Reviewer:** Agent 01 — CTO / Architecture

Source presence is not runtime verification. Status vocabulary follows AGENTS/README.md.

| Area | Latest source evidence | Status / verification | Owner / dependency |
|---|---|---|---|
| Frontend chat/UI | frontend/src/App.tsx, api/client.ts, hooks/useChatWorkspace.ts, styles.cycle02.css | IMPLEMENTED_UNVERIFIED; A4 reports 13 Node tests passed in extracted patch workspace; no npm build/browser proof | A4; preserve Figma |
| Figma design | Figma URL and seven frames recorded in AGENTS/AGENT-04.md | IMPLEMENTED_UNVERIFIED; frame 3:274 needs correction | A4 |
| Conversation API | backend/app/routers/conversations.py | Existing chat/list/create/messages and request-bound SSE | IMPLEMENTED_UNVERIFIED | A3; no auth |
| Local provider | backend/app/providers/openai_compatible.py | Timeouts, concurrency bound, typed errors, strict SSE | IMPLEMENTED_UNVERIFIED | A2 |
| Mock/local selection | backend/app/config.py, providers/mock.py, registry.py, routers/models.py | Deterministic labelled mock and local-only provider validation | IMPLEMENTED_UNVERIFIED | A2; Compose wiring A6 |
| Provider tests | tests/model/test_provider.py, test_mode_config.py, test_registry.py | Tests present; A2 reports not executed | A2/A6 |
| Compose inference | compose.yaml | Default API service lacks explicit INFERENCE_MODE/INFERENCE_BACKEND injection; llama.cpp optional cpu profile | NOT_STARTED for default mock integration | A6 |
| Alembic | backend/alembic.ini, migrations/env.py, versions/0001_durable_agent_runs.py | Explicit DDL migration restricted to three Agent Runtime tables; existing schema adoption is manual | IMPLEMENTED_UNVERIFIED | A3; PostgreSQL adoption tests |
| Durable run models | backend/app/agent_models.py | AgentRun, RunEvent, RunCheckpoint with digest-bound idempotency and sequence constraints | IMPLEMENTED_UNVERIFIED | A3 |
| Durable worker | backend/app/agent_worker.py | DB-polled lease worker records interruption and reclaims fixed deterministic math.add tool | IMPLEMENTED_UNVERIFIED; no heartbeat/PG recovery proof | A3 |
| Run API | backend/app/routers/runs.py | Submit/status/event replay/cancel endpoints; digest mismatch returns 409 | IMPLEMENTED_UNVERIFIED; no PostgreSQL API integration | A3 |
| Tools | backend/app/agent_tools.py | Typed fixed read-only math.add; no arbitrary shell | IMPLEMENTED_UNVERIFIED; not model planned | A3 |
| Auth/workspace isolation | No auth dependencies/owner keys on chat/run | NOT_STARTED; APIs local-trust only | A3 |
| Knowledge ingestion | backend/app/knowledge/service.py | Input validation, duplicate reuse, caller-owned transaction, chunks, indexed/empty status | IMPLEMENTED_UNVERIFIED | A5; pytest not run |
| Knowledge CRUD/scope | same service | Source/chunk get/list/delete filter by scope | IMPLEMENTED_UNVERIFIED; ScopeRef not auth | A5/A3 |
| Lexical retrieval | lexical_search in service.py | Bounded deterministic SQL search, source/chunk IDs, offsets and score | IMPLEMENTED_UNVERIFIED | A5 |
| Parser/extraction | backend/app/knowledge/extraction.py; chunking.py | Windows path normalization and actual line separators/chunk boundaries | IMPLEMENTED_UNVERIFIED | A5 |
| File edge tests | tests/files/test_extraction_edge_cases.py | Tests present, not executed | A5/A6 |
| Memory service tests | tests/memory/test_knowledge_service.py | SQLite sync facade tests present; not executed | A5/A6 |
| Embeddings/vector RAG | No pgvector column or migration | NOT_STARTED | A5/A2/A3 |
| Vision | VisionAdapter contract only; no real local vision provider | NOT_STARTED | A2/A5 |
| MCP/Skills | No active MCP execution or skills runtime found | NOT_STARTED | A3 |
| Sandbox | No restricted coding execution supervisor | NOT_STARTED | A3/A6 |
| Test harness | tests/run-tests.ps1 absent; tests/results ignore absent | NOT_STARTED | A6 |
| Windows Docker acceptance | no owner-run PowerShell/Docker results observed | BLOCKED | Owner/A6 |

## Key contracts

- D-012: migration-first schema evolution and data-preserving adoption.
- D-013: durable AgentRun, typed versioned events, monotonic per-run sequence and replay.
- D-014: explicit provider capability contract and separate schema-validated tool execution.
- D-015: isolated sandbox trust boundary.
- D-016: root tests/ canonical.
- D-017: liveness, DB readiness and inference health distinct.

## Explicit security and capability limits

- Current run/chat APIs have no auth or tenant authorization. Keep the instance on trusted local networking only.
- ScopeRef and scope_id are data filters, not identity or authorization.
- Durable worker is a fixed deterministic tool vertical slice, not a fully autonomous model-planned coding agent.
- No persisted embeddings, vector retrieval, model-backed vision, MCP runtime, skills engine or sandbox execution.
- Readiness endpoint checks PostgreSQL only; it does not prove model availability.

## Verification boundary

GitHub source review only. No local git status/fetch, PowerShell, Docker Compose, backend pytest suite, Ruff, npm build or browser QA was executed by A1. A4's 13/13 Node test result is from its extracted patch workspace and must be rerun in a full checkout. A5's project pytest suite did not run. No status is TESTED_PASS without actual reproducible execution.
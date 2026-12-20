# CYCLE-02 — Code-to-Architecture Traceability

**Review date:** 2026-12-20  
**Repository:** AbolfazlMohammady/Ai-coder  
**Source baseline:** main after A2 provider-hardening and mock/local mode commits  
**Reviewer:** Agent 01 — CTO / Architecture

Source presence is not runtime verification. Status vocabulary follows AGENTS/README.md.

| Area | Source/API evidence inspected | Current evidence/status | Owner / dependency |
|---|---|---|---|
| Frontend chat/UI | frontend/src/App.tsx | A4 reports cycle work complete; build/browser evidence unavailable to A1 — IMPLEMENTED_UNVERIFIED | A4; preserve UI/Figma |
| Conversation API | backend/app/routers/conversations.py | list/create/messages/chat; request-bound SSE — IMPLEMENTED_UNVERIFIED | A3; auth later |
| Conversation persistence | backend/app/models.py | Conversation/Message; no owner/workspace columns — IMPLEMENTED_UNVERIFIED | A3 |
| Local inference config | backend/app/config.py; providers/registry.py | INFERENCE_MODE mock/local; hosted backend config rejected — IMPLEMENTED_UNVERIFIED | A2 |
| Mock provider | backend/app/providers/mock.py; routers/models.py | Deterministic demo labelled not an AI model — IMPLEMENTED_UNVERIFIED | A2; demo/test only |
| Local provider | backend/app/providers/openai_compatible.py | Bounded concurrency, deadlines, typed provider errors, strict SSE sentinel validation — IMPLEMENTED_UNVERIFIED | A2 |
| Local model service | compose.yaml | llama.cpp cpu profile with placeholder path; Compose mock/local mode wiring pending — IMPLEMENTED_UNVERIFIED | A2+A6 |
| GPU inference | compose.yaml | Optional vLLM/SGLang profiles; no passthrough test — IMPLEMENTED_UNVERIFIED | A2+A6 |
| Provider tests | tests/model/test_provider.py; tests/model/test_mode_config.py | New adapter/mode test source exists; not executed in this review — IMPLEMENTED_UNVERIFIED | A2; A6 runner |
| Model manifest | tests/models/manifest.example.yaml | Operator-reviewed template; no selected artifact/revision/hash evidence — IMPLEMENTED_UNVERIFIED | A2 + owner |
| Liveness/readiness | backend/app/main.py | readiness checks DB only, not model availability — IMPLEMENTED_UNVERIFIED | A2+A6 |
| Authentication | No user/session/auth dependency found | NOT_STARTED | A3 |
| Workspace isolation | Conversation/Message lack owner/workspace; scopes alone are not ACL | NOT_STARTED | A3+A5 |
| Migrations | main.py invokes Base.metadata.create_all; no Alembic config/revisions found | NOT_STARTED | A3; D-012 |
| Durable runs | No AgentRun/RunEvent/checkpoint lifecycle found | NOT_STARTED | A3; D-013 |
| Event replay/cancel | No persisted sequence/replay/cancel API found | NOT_STARTED | A3; D-013 |
| Typed tools | Provider returns text; no registered permission-gated invocation path found | NOT_STARTED | A2+A3; D-014 |
| MCP | No protocol client/manager execution path found | NOT_STARTED | A3 |
| Skills | No active loader/catalog/policy runtime found | NOT_STARTED | A3 |
| Sandbox | No isolated command runner/supervisor found | NOT_STARTED | A3+A6; D-015 |
| Knowledge persistence | backend/app/knowledge/models.py and service/extraction/chunking modules | Models/helpers exist; schema lifecycle not migrated — IMPLEMENTED_UNVERIFIED | A5+A3 |
| Lexical retrieval | backend/app/knowledge/retrieval.py | Lexical primitive; optional in-memory cosine only — IMPLEMENTED_UNVERIFIED | A5 |
| Embedding/vector RAG | No pgvector column/extension/migration found | NOT_STARTED | A5+A2+A3 |
| File upload/storage | No authenticated upload API/object-store runtime observed | NOT_STARTED | A5+A6 |
| Vision/multimodal | Current provider is text-only; no image content path | NOT_STARTED | A2+A5 |
| Windows/Docker end-to-end | No local shell/Desktop/PowerShell execution channel | BLOCKED | Owner+A6 |

## Cross-agent contracts (AGENTS/DECISIONS.md)

- D-012: migration-first schema evolution and data-preserving adoption.
- D-013: durable AgentRun, versioned typed events, monotonic per-run sequence, persist-before-publish and replay.
- D-014: explicit provider capability boundary and separately validated tool execution.
- D-015: isolated sandbox trust boundary; no shell in API/worker/host.
- D-016: root tests/ canonical; legacy backend/tests/ consolidation coordinated by owners.
- D-017: liveness, DB readiness and inference health remain distinct.

## Windows + Docker Desktop policy

1. No dedicated server assumed. Hardware limits remain unknown until owner shares CPU, RAM, GPU/VRAM and free disk.
2. Keep base graph minimal; auxiliary worker/cache/vector/telemetry/browser/sandbox services are opt-in when implemented.
3. Mock is not a model. Local mode uses operator-supplied artifacts. Exactly one inference engine profile at a time; no automatic downloads.
4. Bound context/output/concurrency. Set numeric resource limits only after target hardware is measured.
5. Current /health/ready checks PostgreSQL only. Chat availability also requires inference health/model readiness.
6. Compose must wire the A2 mode selection before claiming a working default Windows startup path.

## Verification boundary

GitHub-only source review. No local git status/fetch, PowerShell, Docker, pytest, Ruff, npm build, browser QA or model load was executed by A1. No model quality, hardware minimum or throughput is claimed. Owner-run logs or successful CI are required before TESTED_PASS.

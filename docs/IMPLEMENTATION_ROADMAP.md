# AI-Coder Implementation Roadmap

**Status:** Proposed sequencing grounded in current repository inspection.  
**Reviewed:** 2026-12-20

## Current baseline

Runnable foundation: React 19/Vite, FastAPI, PostgreSQL, conversation persistence, OpenAI-compatible text streaming, health endpoints and Compose. Compose declares optional llama.cpp, vLLM, SGLang and Ollama profiles; profile declarations do not prove a model loads or that GPU passthrough works.

Not implemented: auth, workspace ownership, Alembic migrations, Redis worker, durable agent runs, typed tools, MCP execution, skill/plugin registry, memory/RAG, uploads, sandbox, reverse proxy, observability stack and comprehensive E2E/security suites.

## Phase 0 — Local inference foundation (P0)

1. Reconcile README/config with no-cloud self-hosting.
2. Define provider-independent typed adapter interface.
3. Add capability metadata, model profiles and model health.
4. Implement engine adapters for local engines behind the interface.
5. Add deterministic mock inference conformance tests.
6. Verify real local inference with a model artifact on known hardware.
7. Pin production image/model revisions after compatibility checks.

Acceptance: clean deployment does not require external LLM credentials; a configured local model generation smoke test passes; tests prove no silent remote fallback.

## Phase 1 — Identity and database lifecycle (P0)

1. Introduce Alembic; remove production startup `create_all`.
2. Add User, Session, Workspace and membership models.
3. Add workspace ownership/FKs to conversations, messages and artifacts.
4. Implement tenant-aware service/repository boundaries and authorization.
5. Add audit log, secret references and secure session handling.
6. Test cross-user/workspace denial and migration upgrade paths.

Acceptance: unauthenticated access is denied; changing resource IDs cannot access another tenant; migrations work from clean and supported prior schema.

## Phase 2 — Durable Agent Runtime (P0)

1. Add Redis and a dedicated worker.
2. Add AgentRun, PlanStep, RunEvent, ToolInvocation, Approval and checkpoint tables.
3. Define typed state machine and versioned event envelope.
4. Add submit/status/event-replay/cancel/resume APIs.
5. Implement leases, heartbeat, idempotency, bounded retries and recovery.
6. Decouple browser SSE lifetime from the worker run.

Acceptance: API/browser disconnect does not kill a task; worker restart resumes safely; duplicate delivery does not repeat external side effects.

## Phase 3 — Tools, policies and sandbox (P1)

1. Add tool manifests and JSON Schema validation.
2. Add central authorization, approval and audit pipeline.
3. Implement read-only project/file tools before writes and shell.
4. Add disposable sandbox supervisor with non-root execution.
5. Add CPU/RAM/process/disk/time limits and network deny-by-default.
6. Add patch, Git diff, tests and verification evidence.

Acceptance: permission-denied and sandbox boundary tests pass; API/host never executes model-generated shell; no Docker socket or host root mount.

## Phase 4 — MCP, skills and integrations (P1)

1. Use official MCP Python SDK behind internal interfaces.
2. Start with stdio and Streamable HTTP.
3. Add per-server allowlists, scoped credentials, timeouts, output caps and approvals.
4. Add versioned skill manifests, provenance, scopes and permission review.
5. Keep skill packages instruction-only by default; no bundled script auto-execution.
6. Add plugin manifests for integrations without importing arbitrary remote code.

Acceptance: MCP protocol, transport security, permission and prompt-injection tests pass.

## Phase 5 — Memory, RAG and multimodal (P1)

1. Add upload validation and object storage.
2. Add isolated document parser worker and provenance-aware chunks.
3. Add PostgreSQL full-text plus pgvector.
4. Evaluate Persian/English embedding model on actual repositories.
5. Add scoped project/user memory with inspect/export/delete controls.
6. Add vision model profile and typed image parts after runtime compatibility tests.

Acceptance: retrieval has source references, tenant ACL and deletion propagation; unsupported modalities fail explicitly.

## Phase 6 — Operations and hardening (P1 ongoing)

1. Add TLS reverse proxy and publish only ingress.
2. Add OpenTelemetry instrumentation, metrics and dashboards.
3. Add backup/restore drills and failure recovery playbooks.
4. Add image/dependency/model provenance and upgrade policy.
5. Add load, failure and security regression suites.
6. Measure capacity on actual target hardware/model stack.

Acceptance: reproducible install, measured capacity envelope, tested restore and no known critical security gaps.

## Explicit non-goals

- Training a foundation model from scratch.
- Requiring OpenAI, Anthropic, Gemini or OpenRouter credentials.
- Claiming open-weight parity with closed frontier models without benchmark evidence.
- Introducing microservices/Kubernetes before measured need.
- Enabling unrestricted arbitrary shell, Docker socket access or auto-executing third-party plugins.


## CYCLE-02 integration order and exit gates

1. **A2 provider + A6 harness/Compose:** preserve A2's explicit mock/local split and adapter failure semantics. A6 must wire Compose defaults to the intended deterministic mock/demo path without hosted keys or weight downloads, and make local llama.cpp opt-in with a supplied GGUF. Validate the pinned llama.cpp command/health path and fail clearly for absent/unreadable model files.
2. **A3 migrations + identity:** replace startup create_all only with a forward-only Alembic baseline/adoption path that preserves existing local data. Define owner/workspace identifiers and authorization before A5 claims tenant security.
3. **A3 durable run vertical slice:** persistent run state, monotonic sequenced events, deterministic read-only mock tool, replay and persisted cooperative cancellation. Browser SSE disconnect must not own worker lifetime. Start with a single local worker; add Redis only with explicit need and measured resource budget.
4. **A5 safe ingestion/retrieval:** explicit transaction boundary, scope-checked list/get/delete and deterministic bounded lexical retrieval with source/chunk provenance. Scope fields alone are not authorization. Do not claim vector RAG before persisted embeddings and migrations.
5. **A4 frontend integration:** preserve A4-owned UI/Figma changes. Connect only to implemented API contracts; unavailable run/project/file features must be disabled or clearly marked as previews.
6. **Cross-cutting verification:** root tests/ is canonical (D-004/D-016). Local Docker Desktop logs or successful CI are required for TESTED_PASS.

### CYCLE-02 blockers

- No local owner machine/Docker/PowerShell execution channel is available to this architecture review.
- Local hardware is unknown; model choice, memory limits and throughput targets remain uncommitted.
- A2 has implemented mock/local selection and provider hardening, but Compose mode wiring, CPU profile verification and real GGUF load remain open with A6.
- Shared durable run/provider/migration contracts still require A3/A2 implementation and integration tests.
- Existing backend/tests/ remains legacy placement. A1 does not move it; A6 coordinates consolidation with A2/A3/A5.

## Final integration gates — post A4/A5 integration

A4 frontend source/Figma work and A5 scoped knowledge/parser fixes are now present on main, but runtime acceptance remains incomplete.

1. A6 wires explicit default mock/local mode to Compose and adds tests/run-tests.ps1 plus redacted tests/results output. No-model startup must be verified.
2. A4 corrects the mobile-chat Figma frame, creates package-lock.json if npm ci is required, runs npm ci/build and browser/mobile checks, and keeps durable-run UI integration limited to implemented contracts.
3. A3 validates migrations on clean and existing PostgreSQL databases; tests worker concurrency, lease recovery after process restart, event ordering and cancellation races. Existing schema stamping is only after manual inspection.
4. A5 executes memory and extraction pytest suites and fixes any failures; no auth, vector RAG or vision claims.
5. Owner executes the final Windows + Docker Desktop runner and shares output.

CYCLE-02 remains IN_PROGRESS until the end-to-end gates pass.
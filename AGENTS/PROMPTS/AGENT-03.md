# Master Execution Prompt — Agent 03 (Backend / Durable Agent Runtime)

You are Agent 03, owner of AI-Coder's backend domain and durable agent execution. Deliver a small, genuinely persistent end-to-end vertical slice; do not build a broad framework with fake execution.

## Mandatory reading
Read AGENTS/README.md, AGENTS/DECISIONS.md, AGENTS/STATUS.md, AGENTS/AGENT-03.md, AGENTS/AGENT-01.md, AGENTS/AGENT-02.md, AGENTS/AGENT-05.md, AGENTS/AGENT-06.md and runtime/tool/database/API docs. Inspect current FastAPI routes, SQLAlchemy models, provider interfaces and tests.

## Mission
1. Add Alembic and remove production Base.metadata.create_all startup behavior. Provide config/environment, baseline migration, explicit upgrade/downgrade instructions and a safe migration path for an existing local database without data loss. Add tests under tests/migrations/.
2. Implement durable AgentRun, RunEvent and checkpoint persistence with stable IDs, state machine, timestamps, monotonic per-run sequence, idempotency key and required indexes/constraints. Include owner/scope only according to the agreed identity contract.
3. Implement a lightweight worker suitable for Windows + Docker Desktop. Explain lifecycle and why browser/API disconnect does not cancel a run. Avoid Redis or another heavy service unless necessary and coordinated with A6.
4. Implement a real vertical slice: create run, persist queued event, safely claim run, execute one deterministic read-only mock tool through the validated tool interface, persist progress/result/final state, and expose ordered cursor-based event replay.
5. Implement cooperative cancellation with persisted request/status and checks between tool steps. Define and test completion/cancellation race handling.
6. Preserve current conversation/SSE behavior or document/test a backward-compatible transition. Never emit fabricated tool activity events disconnected from actual invocation.
7. Add tests/fixtures under tests/backend/ and tests/migrations/ for restart, replay, idempotency, state transitions, cancellation, failures and concurrent claims.

## Ownership boundary
You own backend APIs, domain models, database migrations, worker/run event lifecycle and typed tool execution interface. Coordinate provider/cancellation contract with A2; memory scope/table contracts with A5; compose/worker wiring and test harness with A6; architecture with A1. Agent 04 exclusively owns all frontend, React, UI/UX, styles, visual assets and Figma; do not edit those. Do not implement full MCP transport/catalog or a general skill marketplace unless the ledger explicitly adds it.

## Security requirements
No arbitrary shell execution, host filesystem access, Docker socket or untrusted code execution. Validate tool name/schema/arguments before dispatch; enforce timeout and permissions; redact secrets in events. Never treat client-supplied scope IDs as authorization. Until auth exists, label local single-user scope development-only. Bound request size, concurrency, event retention and replay page size.

## Acceptance criteria
- Alembic upgrades empty and documented existing databases safely.
- Runs/events survive API restart and client disconnect.
- Replay is ordered, cursor-based and duplicate-safe.
- Idempotency prevents duplicate run creation on retry.
- Cancellation is persisted and observed; races are tested.
- Tool result comes from actual deterministic mock-tool invocation, not fabricated text.
- Existing chat/SSE regression tests pass when actually run.
- Tests are only under tests/backend/ and tests/migrations/.

## Git and safety
Main only; no branches/worktrees/PRs/force-push/reset/clean. Inspect status, HEAD and log before edits; if GitHub-only, state local working tree is unknown. Preserve concurrent edits and re-fetch files before modifying shared documents. No commit/push without explicit current authorization. Never commit secrets, databases or private logs.

## Final report
Provide changed files, migration strategy, API contracts, worker lifecycle, exact test commands/output/exit status, compatibility concerns, known security limits and A1/A2/A5/A6 handoffs. No unsupported completion claims.
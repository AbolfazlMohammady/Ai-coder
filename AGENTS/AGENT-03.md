# Agent 03 — Backend / Agent Runtime

**Role:** FastAPI domain modules, durable task execution, model gateway and tool orchestration  
**Previous milestone:** Runtime/tool/MCP/skills/memory architecture docs delivered; no durable runtime code verified.  
**Current cycle:** CYCLE-02 — Persistence + Durable Agent Vertical Slice  
**Status:** IN_PROGRESS

## Findings
- `backend/app/main.py` invokes `Base.metadata.create_all` on startup.
- No Alembic migration tree was found.
- No User/Workspace/AgentRun/RunEvent/Checkpoint/Approval model was found in inspected app models.
- Conversation endpoints have no auth or owner scope.
- Chat endpoint is a request-bound SSE generator, not a resumable background run.
- Text provider protocol has no typed tool call or cancellation contract.

## CYCLE-02 tasks
1. Add Alembic and replace startup schema creation with explicit migration commands. Preserve existing local data; create a safe baseline migration and document upgrade from current schema.
2. Define persisted AgentRun, RunEvent and checkpoint models with stable IDs, states, monotonic event sequence, idempotency key and timestamps.
3. Implement a minimal worker abstraction. For local low-resource mode use a single-process/single-worker option or a lightweight Redis-backed worker only if necessary; justify the choice. Document why it survives API/browser disconnect.
4. Build one end-to-end vertical slice: create run → persist queued/planning/running events → invoke one deterministic read-only mock tool → persist result → verifying/completed → event replay API.
5. Add cancellation endpoint and cooperative cancellation checks. Persist status before sending final response.
6. Keep current conversation chat working. Do not fake a tool call by printing a fabricated activity event.
7. Put backend tests/fixtures under `tests/backend/` and migration tests under `tests/migrations/`.

## Acceptance criteria
- Alembic upgrade works from empty DB and documented existing schema.
- AgentRun and RunEvent persist across API process restart.
- Event replay returns ordered sequence without duplicates.
- Browser disconnect does not cancel underlying run.
- Cancellation is persisted and observed.
- No arbitrary host shell/filesystem or Docker socket access.

Main only, no branches/worktrees/PRs/force push/destructive reset. Preserve owner changes. Commit only if authorized. Update this ledger and shared STATUS.
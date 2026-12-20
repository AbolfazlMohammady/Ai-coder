# CYCLE-04 Assignment — Agent 03 (Backend / Chat Integration / Agent Runtime)

**Mission:** connect the existing chat and persisted conversation lifecycle to the real provider contract. The backend must return real local model output or an honest actionable error; do not add a second provider implementation.

## Read first
Follow AGENTS/CYCLE-04/README.md and AGENTS/PROMPTS/AGENT-03.md. Inspect FastAPI routers, conversation services, provider interfaces, AgentRun worker, migrations, jobs and tests on latest main.

## Deliverables
1. Trace the chat request path and identify why the visible DEMO MOCK response is returned. Verify settings precedence and route behavior; do not assume Compose is the only source.
2. Integrate chat/conversation route with A2's provider interface so mock returns the deterministic demo and local streams real provider deltas. Do not duplicate HTTP/SSE parsing or instantiate a second client.
3. Preserve conversation persistence and streaming compatibility. Persist assistant messages only according to the established completion/error contract; partial/interrupted streams must not be represented as completed answers.
4. Normalize provider errors into stable API events/responses: unavailable runtime, model missing/not loaded, timeout, upstream protocol failure, cancellation and overload. Do not expose secrets or internal URLs.
5. Propagate client disconnect/cancellation to provider where supported. Avoid orphaned requests, leaked concurrency slots or duplicate persisted messages.
6. Keep AgentRun PostgreSQL lease/event/replay/cancel lifecycle separate from Celery Knowledge jobs. Do not move AgentRun to Redis/Celery.
7. If typed model tool-call output is unavailable from A2, keep tool execution disabled and explain it. Never parse arbitrary assistant prose as tool instructions. Do not introduce shell execution.
8. Add deterministic backend tests under tests/backend/ and/or tests/model/ using fake local HTTP transports. Cover mode selection, persistence, streaming, errors, disconnect/cancellation and regression compatibility.

## Ownership
Own relevant conversation routers/services, backend/app/agent_* and run routes/schemas only when required, tests/backend/** and AGENTS/AGENT-03.md. A2 owns provider adapters; A6 Compose/harness; A4 frontend; A5 Knowledge; A1 shared contracts/final status. Do not edit their domains or migrations unless a documented contract requires it and coordination occurs.

## Acceptance
- Mock mode remains explicitly identified as demo, never AI.
- Local mode streams actual provider deltas through the existing chat API.
- Upstream failures are actionable; no silent mock or hosted fallback.
- Conversation persistence is correct for success, failure and cancellation.
- Client disconnect does not corrupt durable AgentRun state; cancellation semantics are tested.
- Tests are deterministic and require no weights or commercial API keys.
- No fake tool events, arbitrary shell or duplicate provider client.

## Git/evidence
Main only; no branches/worktrees/PRs/force-push/reset/clean. Owner authorized direct commits to main. Preserve concurrent commits. Never commit secrets, local DBs or raw prompts. Mark tests not run as unverified.

## Final report
Changed files/SHAs; exact chat API/SSE behavior; persistence/cancellation semantics; tests/output/exit codes; unsupported capabilities and A2/A4/A1 handoffs.

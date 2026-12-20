# Agent Runtime

**Status:** CYCLE-02 initial durable vertical slice implemented in source; runtime/database verification remains `IMPLEMENTED_UNVERIFIED`.
**Owner:** Agent 03 — Principal Backend / Agent Runtime.
**Reviewed:** 2026-12-20.

## CYCLE-02 implementation status (2026-12-20)

The first durable vertical slice is now present in source:

- SQLAlchemy persistence: `AgentRun`, `RunEvent`, and `RunCheckpoint`, including idempotency, state version, leases, cancellation timestamp, and unique per-run sequence constraints.
- Alembic is the explicit schema lifecycle. API startup no longer calls `Base.metadata.create_all`. The explicit migration creates only Agent Runtime tables and does not call `Base.metadata.create_all` across metadata owned by other agents. Adoption of an existing schema is manual: inspect required tables/columns and only then use Alembic stamp.
- A DB-polled worker runs independently of the HTTP/browser request. It claims queued or lease-expired runs, records lifecycle events, and reclaims an abandoned run after lease expiry.
- One typed, fixed, read-only built-in tool is enabled: `math.add`. Input is validated with Pydantic before dispatch; unknown tools and extra fields are rejected. No shell, host filesystem, arbitrary Python, Docker socket or remote LLM is available on this path.
- APIs: `POST /api/v1/runs`, `GET /api/v1/runs/{id}`, `GET /api/v1/runs/{id}/events?after=0&limit=100`, and `POST /api/v1/runs/{id}/cancel`.
- Tests for tool validation, terminal-state behavior, persistence, event ordering, checkpoint storage and idempotency are under root `tests/backend/` and `tests/migrations/`.

The first slice is intentionally local and single-user. Reusing an idempotency key with a different normalized request body returns HTTP 409. Run APIs have no authentication or tenant authorization and must not be exposed to untrusted networks. Worker lease recovery and PostgreSQL migration behavior are not runtime-verified yet. A worker interruption is persisted and the first deterministic side-effect-free tool can be replayed after lease expiry. The initial worker has no heartbeat; the current deterministic tool has a five-second timeout and the default lease is thirty seconds. Streaming event tailing, approvals, pause/resume, deadlines, retention, sandbox execution and a complete ToolInvocation audit table remain future work.

Migration commands:

```powershell
python -m alembic -c backend/alembic.ini upgrade head
python -m alembic -c backend/alembic.ini current
```

For the backend container after rebuilding the image:

```powershell
docker compose exec api alembic -c /app/alembic.ini upgrade head
```

Migrations do not run automatically during API startup. Back up an existing database and verify the additive migration on a copy before upgrading an important database.

**Verification:** Source is committed to `main`; no local pytest, Ruff, Alembic/PostgreSQL or Docker command was executed by the GitHub-only environment. Status remains `IMPLEMENTED_UNVERIFIED`.

---

## Purpose

Turn a user request into a durable, observable, permission-controlled task. A tool step is complete only after the registered tool actually runs and its result is persisted. A task is complete only after the requested outcome is evaluated against evidence.

The runtime must support typed plans/events, durable state, cancellation, pause/resume, retries, deadlines, budgets, human approval and replayable streaming. It must remain independent of model vendors and default to self-hosted inference.

Non-goals for the first slice: multi-agent orchestration, open-ended autonomy, automatic model downloads and unrestricted terminal execution.

## Boundaries

FastAPI owns auth, run submission/read APIs, approval endpoints, policy decisions and event delivery. It does not own long-running work or execute model-generated shell.

The durable worker claims jobs, loads bounded context, calls the orchestrator and persists transitions. It has no ambient host access and delegates isolated execution to a separate sandbox supervisor.

The inference gateway selects adapters and negotiates capabilities. It returns typed messages and typed tool-call candidates. The runtime owns policy, validation, execution, retry and verification.

## Lifecycle

States: `queued`, `planning`, `running`, `awaiting_approval`, `paused`, `verifying`, `completed`, `failed`, `cancelled`, `expired`.

Allowed transitions:

| From | To | Trigger |
|---|---|---|
| queued | planning | Worker claims run with valid lease |
| planning | running | Valid plan persisted |
| planning | completed | No-tool response persisted |
| planning | failed | Permanent planning/contract error |
| running | awaiting_approval | Policy requires approval |
| awaiting_approval | running | Approval granted and still valid |
| awaiting_approval | cancelled | Approval denied or run cancelled |
| running | paused | Safe checkpoint committed |
| paused | running | Authorized resume |
| running | verifying | Steps reached terminal observations |
| verifying | completed | Acceptance checks pass |
| verifying | running | Repairable gap and budget remain |
| any non-terminal | cancelled | Cancellation committed |
| any non-terminal | failed | Unrecoverable error/budget exhausted |
| queued/planning/running/paused | expired | Run deadline passed |

Terminal states are immutable. Re-running creates a new run linked by `parent_run_id`. Every transition is validated in a domain service and persisted transactionally with an event.

## Typed plan

Plan output must be structured and validated, not parsed from arbitrary prose. A plan includes goal, acceptance criteria, bounded steps, dependency IDs and tool IDs. Validate step limits, duplicate IDs, dependency cycles, tool existence, scope and budgets. The model cannot grant itself permissions.

If structured planning fails, retry once with constrained output if supported; otherwise fail with a visible contract error or return safe text-only output without tools. Never convert free-form assistant prose into tool invocations.

## Persisted entities

### AgentRun
ID; workspace/conversation/requesting user IDs; optional parent run; status and status version; goal and final answer; safe failure code/message; immutable model and policy snapshots; plan revision; attempts; workspace-scoped idempotency key; lease owner/expiry; cancellation/pause timestamps; deadline; token/time budgets and usage; lifecycle timestamps.

### RunEvent
ID; run ID; monotonic sequence unique per run; type; bounded JSON payload; timestamp; trace ID. Never store secrets, unbounded output or binary content in event payloads.

### RunCheckpoint
ID; run ID; sequence; checkpoint kind; versioned JSON state or opaque adapter checkpoint ref; state schema version; timestamp.

### ToolInvocation
ID; run/step/tool ID and immutable version; canonical input digest; validated/redacted input; status; permission/approval IDs; start/end/duration/exit code; bounded output and truncation flag; error code; idempotency key; trace ID.

### ApprovalRequest
Run and invocation IDs; policy; action summary and risk; exact resource/permission set; pending/approved/denied/expired/cancelled status; deciding actor/reason; expiry and timestamps.

Policy and approval decisions also need append-only audit events. Do not treat mutable JSON as the only audit record.

## Event protocol

Persist a versioned envelope: `version`, `run_id`, monotonic `sequence`, `type`, `occurred_at`, `trace_id`, bounded `payload`.

Events: `run.queued`, `run.started`, `run.status_changed`, `plan.created`, `plan.revised`, `step.started`, `step.completed`, `step.failed`, `tool.started`, `tool.output`, `tool.completed`, `tool.failed`, `approval.required`, `approval.decided`, `checkpoint.created`, `run.paused`, `run.resumed`, `verification.started`, `verification.result`, `usage.updated`, `run.warning`, `run.completed`, `run.failed`, `run.cancelled`.

Allocate sequence numbers transactionally. SSE is a view over the event table; reconnect with `Last-Event-ID` or `after=<sequence>`, replay missed events and then tail. Browser disconnect must not cancel a run.

## Leases, retry and idempotency

Claim work with DB leases (e.g. `SELECT ... FOR UPDATE SKIP LOCKED`) and unique lease owners. Heartbeats renew valid leases. Expired leases allow recovery from the latest committed checkpoint.

Persist invocation intent before a side effect and result before advancing. Never retry an external side effect unless the adapter declares idempotency. Retry only classified transient failures with bounded exponential backoff, jitter, max attempts and an overall deadline. Validation, permission, not-found and policy errors are permanent.

Use a transactional outbox or DB-backed queue table so a committed run cannot lose its enqueue event. Redis is coordination/fan-out, not canonical run storage.

## Cancellation, pause and approval

Cancellation is durable: set `cancel_requested_at`, emit an event, check before each model/tool call and terminate sandbox processes after a grace period if cooperative cancellation fails.

Pause only at safe boundaries after observations and a checkpoint have been committed. Resume validates authorization, schema version, remaining budget and pending approvals.

Approval binds to exact tool ID/version, canonical input digest, resource target, requested scope and expiry. A changed payload requires fresh approval.

## Budgets

Enforce server-side limits for wall time, model/tool call counts, plan steps/revisions, provider-reported tokens, retries, per-tool timeout, tool output/artifact size, concurrent runs and sandbox CPU/memory/process/disk. Record missing or approximate provider usage honestly.

## Orchestration decision

Define an AI-Coder-owned `AgentOrchestrator` port. Domain services own state transitions, authorization, idempotency and audit; no framework types leak into API/domain models.

LangGraph is a strong candidate because persistence/checkpoint and interrupt facilities cover durable threads and human-in-the-loop pause/resume. Before adopting it, compare against a small persisted state machine using fault injection: worker death after checkpoint, death during tool invocation, duplicate delivery, approval/resume after restart, checkpoint schema upgrade, cancellation during active model/sandbox work. Adopt behind the port only if those tests pass and it improves correctness/maintainability.

OpenHands Software Agent SDK is a valuable reference for separating workspace execution from agent APIs/events; assess as an optional coding-workspace adapter after security/license review, not wholesale integration.

## Proposed API

- `POST /api/v1/runs`: enqueue with conversation/workspace, user goal, optional model profile and idempotency key.
- `GET /api/v1/runs/{id}`: status, plan summary, budget and final result.
- `GET /api/v1/runs/{id}/events?after=0`: event replay/stream.
- `POST /api/v1/runs/{id}/cancel`: durable cancellation.
- `POST /api/v1/runs/{id}/pause`: pause at next safe boundary.
- `POST /api/v1/runs/{id}/resume`: resume from a valid checkpoint.
- `POST /api/v1/approvals/{id}/decision`: approve/deny.

All routes require auth and tenant authorization. This API is not implemented merely by documenting it.

## Verification

Final output distinguishes model proposals, actually executed tools, observed outputs, test/command exit codes and acceptance criteria passed/failed/unverified. A model assertion is not evidence.

## Implementation and tests

Milestones: Alembic tables; state machine; outbox/worker; event replay/cancellation; approval/pause/resume; typed tool-call adapter; sandbox adapter; LangGraph comparison.

Unit: transition matrix, invalid transitions, plan graph validation, budgets, event schemas, retry classification, approval digest binding and idempotency.

Postgres integration: event sequence, competing leases, outbox atomicity, checkpoints, lease recovery, approvals and terminal immutability.

Worker/Redis: queue redelivery, restart, cancellation and SSE replay.

Security: cross-tenant access, prompt injection, redaction, payload limits, approval tampering, duplicate side effects and sandbox kill/timeouts.

Mocks do not prove MCP interoperability or process isolation; those require real integration tests.

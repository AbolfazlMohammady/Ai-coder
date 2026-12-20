# Agent Runtime

**Status:** Backend subsystem contract and implementation specification. This document does not claim that the runtime described here is implemented.
**Owner:** Agent 03 — Principal Backend / Agent Runtime.
**Last reviewed:** 2026-12-20.

## 1. Goals and non-goals

The runtime turns a user request into a durable, observable, permission-controlled task. It is not a prompt template that prints a plan and then claims execution. A tool step is complete only after the registered tool actually executes and its result is persisted. A task is complete only after its requested outcome has been evaluated against evidence.

Goals:

- Durable run state independent of an HTTP request or browser connection.
- Typed plans, state transitions, events, tool calls, observations and verification records.
- Cooperative cancellation, pause/resume, retries, deadlines and resource budgets.
- Human approval for operations whose permissions require it.
- Model-provider independence and self-hosted inference as the default.
- Replayable streaming from persisted ordered events.
- Explicit separation between control plane, worker and sandbox.

Non-goals for the first vertical slice: multi-agent orchestration, open-ended autonomous loops, automatic model downloads, an unrestricted terminal, and promises of closed-frontier-model parity.

## 2. Boundaries

The FastAPI process owns authentication, run submission/read APIs, approval endpoints, policy decisions and event delivery. It does not own long-running execution and does not execute generated shell commands.

The worker claims durable jobs, loads bounded context, calls the orchestrator and persists state transitions. It has no ambient host access. It can ask the Sandbox Supervisor to create an execution environment but cannot mount the Docker socket or start privileged containers itself.

The inference gateway owns model adapter selection and capability negotiation. It returns typed assistant messages and typed tool-call candidates. The agent runtime owns policy, validation, execution, retry and verification.

The sandbox is a separate execution plane with disposable workspace instances. A worker cannot silently fall back to executing a command in its own container.

## 3. Run lifecycle

Canonical state values:

- `queued`
- `planning`
- `running`
- `awaiting_approval`
- `paused`
- `verifying`
- `completed`
- `failed`
- `cancelled`
- `expired`

Allowed transitions:

| From | To | Trigger |
|---|---|---|
| queued | planning | Worker claims run with a valid lease |
| planning | running | Valid plan persisted |
| planning | completed | Model answers without tools and response is persisted |
| planning | failed | Planning/model contract fails permanently |
| running | awaiting_approval | Policy requires user/operator approval |
| awaiting_approval | running | Approval granted and still valid |
| awaiting_approval | cancelled | Approval denied or run cancelled |
| running | paused | Safe checkpoint committed and pause requested |
| paused | running | Authorized resume |
| running | verifying | Plan steps reached a terminal observation state |
| verifying | completed | Acceptance checks pass or task is explicitly informational |
| verifying | running | Verification identifies a repairable gap and budget remains |
| any non-terminal | cancelled | Cancellation committed |
| any non-terminal | failed | Retry budget, deadline, or unrecoverable error exhausted |
| queued/planning/running/paused | expired | Run deadline passed |

Terminal states are immutable. Re-running a task creates a new run linked by `parent_run_id`; it does not reopen a terminal run.

Every state transition is checked in one domain service and persisted in a transaction with an event. API handlers and model output cannot set arbitrary states.

## 4. Typed execution plan

A plan is structured data, not free-form prose. Suggested contract:

```json
{
  "goal": "Add input validation to the upload endpoint",
  "acceptance_criteria": [
    "Invalid MIME types are rejected",
    "Existing valid upload flow remains working"
  ],
  "steps": [
    {
      "id": "inspect-upload",
      "description": "Inspect endpoint, schemas and tests",
      "kind": "tool",
      "tool_id": "workspace.search",
      "depends_on": []
    },
    {
      "id": "implement",
      "description": "Apply the smallest patch",
      "kind": "tool",
      "tool_id": "workspace.apply_patch",
      "depends_on": ["inspect-upload"]
    },
    {
      "id": "verify",
      "description": "Run targeted tests and inspect diff",
      "kind": "verification",
      "tool_id": "workspace.run_tests",
      "depends_on": ["implement"]
    }
  ]
}
```

The example is illustrative, not an actual execution. Validate IDs, dependencies, cycles, maximum step count, per-step tool existence, scope and budget before persisting a plan. The planner cannot grant itself permissions. A plan revision is append-only and records why the previous plan changed.

If the model does not return a valid typed plan, do not regex-parse assistant prose into tool calls. Retry once with a schema-constrained request if supported; otherwise fail with a visible model-contract error or fall back to a safe text-only response with no tool execution.

## 5. Persisted entities

The following are domain requirements. Exact SQLAlchemy naming can follow repository conventions.

### AgentRun

- `id` UUID primary key
- `workspace_id`, `conversation_id`, `requested_by_user_id`
- `parent_run_id` nullable
- `status`, `status_version`, `created_at`, `started_at`, `finished_at`
- `goal`, `final_answer`, `failure_code`, `failure_message_safe`
- `model_profile_snapshot` JSONB (immutable effective model selection)
- `policy_snapshot` JSONB (immutable permission context)
- `plan_revision`, `attempt_count`, `max_attempts`
- `idempotency_key` unique within workspace
- `lease_owner`, `lease_expires_at`
- `cancel_requested_at`, `pause_requested_at`
- `deadline_at`, `token_budget`, `tokens_used`, `time_budget_seconds`, `elapsed_ms`
- `created_at`, `updated_at`

### RunEvent

- `id` UUID primary key
- `run_id` FK, `sequence` monotonic integer unique per run
- `event_type`, `payload` JSONB
- `created_at`, `trace_id`
- Never store credentials, full secrets, unbounded tool output or raw binary content in event payloads.

### RunCheckpoint

- `id`, `run_id`, `sequence`, `checkpoint_kind`
- `state_payload` JSONB with versioned, serializable domain state or opaque adapter checkpoint reference
- `state_schema_version`, `created_at`
- Only trusted runtime code writes checkpoints. Checkpoint payloads are subject to size limits and retention.

### ToolInvocation

- `id`, `run_id`, `step_id`, `tool_id`, `tool_version`
- `input_digest`, validated/redacted `input_payload`
- `status`, `permission_decision_id`, `approval_request_id`
- `started_at`, `finished_at`, `duration_ms`, `exit_code`
- bounded `output_payload`, `output_truncated`, `error_code`
- `idempotency_key`, `trace_id`

### ApprovalRequest

- `id`, `run_id`, `tool_invocation_id`
- `requested_by_policy`, `action_summary`, `risk_level`
- `requested_permissions` JSONB, exact consequences and target resource
- `status`: pending / approved / denied / expired / cancelled
- `decided_by_user_id`, `decision_reason`, `expires_at`, timestamps

Store append-only audit events for policy decisions and approval decisions. Avoid treating mutable JSON columns as the only audit record.

## 6. Event protocol

Persist a versioned event envelope:

```json
{
  "version": 1,
  "run_id": "uuid",
  "sequence": 42,
  "type": "tool.started",
  "occurred_at": "2026-12-20T12:00:00Z",
  "trace_id": "trace-id",
  "payload": {
    "invocation_id": "uuid",
    "tool_id": "workspace.search",
    "display_name": "Search workspace"
  }
}
```

Initial event types:

- `run.queued`, `run.started`, `run.status_changed`
- `plan.created`, `plan.revised`
- `step.started`, `step.completed`, `step.failed`
- `tool.started`, `tool.output`, `tool.completed`, `tool.failed`
- `approval.required`, `approval.decided`
- `checkpoint.created`, `run.paused`, `run.resumed`
- `verification.started`, `verification.result`
- `usage.updated`, `run.warning`
- `run.completed`, `run.failed`, `run.cancelled`

Sequence numbers are allocated transactionally. SSE is a view over the event table. The client reconnects with `Last-Event-ID` or `after=<sequence>`; the server replays persisted events before tailing new events. Disconnecting an SSE client does not cancel the run.

## 7. Worker leases, retry and idempotency

Claim work with a database lease (for example `SELECT ... FOR UPDATE SKIP LOCKED`) and a unique lease owner. A worker heartbeat extends the lease only while the run is non-terminal and no cancellation/deadline policy has expired.

A crashed worker's lease eventually expires. A recovery worker loads the latest committed checkpoint and continues only from a safe boundary. Do not retry an external side effect unless the adapter/tool provides an idempotency strategy. Persist an invocation intent before executing it and persist the result before advancing the plan.

Retry only classified transient failures. Use bounded exponential backoff with jitter, maximum attempts and an overall deadline. Validation, permission, not-found and policy errors are not transient. A tool adapter must declare whether retry is safe.

The transactional outbox (or a database-backed queue table) must ensure that committing a queued run cannot lose its enqueue event. Redis is coordination/fan-out, not the canonical run store.

## 8. Cancellation, pause and resume

Cancellation is durable: API writes `cancel_requested_at` and an event. Worker checks before every model/tool call. Sandbox supervisor terminates active processes after a configurable grace period if cooperative cancellation fails. A terminal cancellation event is written only after execution has stopped or the run is marked as requiring operator recovery.

Pause is allowed only at safe boundaries. Before pausing, commit all observations and a checkpoint. Do not pause in the middle of an untracked side effect. Resume validates the requesting user's access, checkpoint schema version, remaining budget and pending approvals.

Approval is scoped to one exact invocation payload digest and resource target. A changed payload, tool version or resource requires a new approval.

## 9. Budgets

Enforce all budgets server-side, not only in prompts:

- maximum wall-clock duration per run;
- maximum model calls and tool calls;
- maximum plan steps and plan revisions;
- input/output token budget when the provider supplies usage;
- maximum retry count;
- per-tool timeout;
- maximum tool output bytes and artifact bytes;
- maximum concurrent runs per user/workspace;
- sandbox CPU, memory, process and disk limits.

Provider-reported usage may be absent or approximate; record provenance and do not invent token counts. A wall-clock limit remains enforceable even when usage is unavailable.

## 10. Orchestration decision

Define an AI-Coder-owned `AgentOrchestrator` port. An orchestration adapter receives typed state and emits typed domain commands/events. Domain services own database state transitions, authorization, idempotency and audit records.

LangGraph is a strong candidate because its documented persistence/checkpoint and interrupt mechanisms support thread continuity and human-in-the-loop pause/resume. However, the repository should not expose LangGraph state classes in API DTOs or database domain models. Before adoption, compare it with a small persisted state machine using fault-injection tests:

1. Worker process killed after checkpoint.
2. Worker process killed during a tool call.
3. Duplicate queue delivery.
4. Approval interrupt and resume after process restart.
5. Checkpoint schema upgrade.
6. Cancellation while model stream or sandbox command is active.

If LangGraph passes these tests and materially reduces orchestration complexity, implement it behind the port. Otherwise keep the explicit state machine. Do not add a second agent framework.

OpenHands Software Agent SDK is a valuable reference for separating workspace execution from agent APIs and events. It may be integrated later as a coding-workspace adapter after a focused security and license review, not copied wholesale.

## 11. API contract (proposed)

- `POST /api/v1/runs`: enqueue a run with conversation/workspace, user goal, optional model profile and idempotency key.
- `GET /api/v1/runs/{run_id}`: status, plan summary, budget and terminal result.
- `GET /api/v1/runs/{run_id}/events?after=0`: ordered event replay/stream.
- `POST /api/v1/runs/{run_id}/cancel`: durable cancellation request.
- `POST /api/v1/runs/{run_id}/pause`: request pause at next safe boundary.
- `POST /api/v1/runs/{run_id}/resume`: resume from a valid checkpoint.
- `POST /api/v1/approvals/{approval_id}/decision`: approve or deny with an explicit decision.

All endpoints require authentication and tenant authorization. This API is not implemented merely by documenting it.

## 12. Verification contract

A task's final response must distinguish:
- what the model proposed;
- what tools actually executed;
- what output was observed;
- which tests/checks ran and their exit codes;
- which acceptance criteria passed, failed or remain unverified.

For a file change, record a diff or content hash and verification command. For a terminal tool, record command identity, exit code and bounded output. A model assertion is not verification evidence.

## 13. Implementation milestones

1. Alembic base and run/event/checkpoint/approval/invocation tables.
2. Domain state machine and transition tests.
3. Queue/outbox plus worker lease/recovery.
4. Event replay endpoint and cancellation.
5. Approval/pause/resume flow.
6. Typed model tool-call adapter and read-only registered tool.
7. Sandbox execution adapter and verification.
8. Orchestrator comparison; choose LangGraph only with passing recovery tests.

## 14. Required tests

Unit: state transition matrix, invalid transitions, plan graph validation, budget accounting, event schema validation, retry classification, approval digest binding, tool idempotency metadata.

Integration with PostgreSQL: monotonic per-run event sequence, lease claiming with competing workers, outbox atomicity, checkpoint persistence, expired lease recovery, approval/resume, terminal state immutability.

Integration with Redis/worker: queue redelivery, worker restart, cancellation propagation, SSE replay after disconnect.

Security: workspace cross-tenant access, prompt-injection in retrieved/tool content, event output redaction, oversized payload, approval tampering, duplicate side effect, sandbox timeout/kill.

Tests must run against real supported dependencies. Mocks are acceptable for isolated unit tests, never as evidence of production sandbox or MCP behavior.

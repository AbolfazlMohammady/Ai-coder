# Agent Runtime

**Status:** CYCLE-02 initial durable vertical slice implemented in source; runtime/database verification remains `IMPLEMENTED_UNVERIFIED`.
**Owner:** Agent 03 — Backend / Agent Runtime.
**Reviewed:** 2026-12-20.

## CYCLE-02 implemented slice

The backend contains database-backed `AgentRun`, ordered `RunEvent` records and versioned
`RunCheckpoint` snapshots. `POST /api/v1/runs` creates an idempotent run; the in-process
worker polls the database, claims a run with a lease, validates and invokes the registered
read-only `math.add` tool, stores the result/checkpoint and marks the run terminal.
`GET /api/v1/runs/{id}/events?after=N&limit=100` replays ordered events and
`POST /api/v1/runs/{id}/cancel` persists a cooperative cancellation request.

The worker is hosted by the API lifespan but work is not hosted by the HTTP request:
closing the browser or disconnecting SSE does not cancel the run. If the API process exits,
the lease expires and a later worker may reclaim the run. The deterministic tool is
idempotent, making this first recovery path safe. This is a local, single-user development
slice, not a multi-tenant production execution boundary.

## Migration lifecycle

Run `python -m alembic -c backend/alembic.ini upgrade head` from the repository root with
the backend package on the Python path. The initial migration uses SQLAlchemy metadata
`create_all(checkfirst=True)` to create missing tables for a clean database while leaving
existing tables/data untouched. It intentionally does not attempt implicit schema
alterations on pre-existing tables. Back up the database and verify the migration on a
copy before upgrading an important database.

In Docker, the backend image includes `alembic.ini` and `migrations/`; after the image is
rebuilt, run `docker compose exec api alembic -c /app/alembic.ini upgrade head` (service
name may differ in a downstream Compose override). Migrations are not run automatically
at API startup.

## Worker and security boundaries

The queue is the PostgreSQL `agent_runs` table; no Redis service is needed for this first
single-worker local mode. Claiming uses row locking with skip-locked semantics and a lease.
The only enabled tool is the typed `math.add` registry entry. Unknown tools, extra input
fields and invalid values are rejected before invocation. No shell, host filesystem,
Docker socket, arbitrary Python, MCP transport or model-selected executable is available.

The run API currently has no authentication or tenant authorization. It is suitable only
for a trusted local development instance and must not be exposed to untrusted networks.
The initial worker is one process-local worker; horizontal scaling and durable outbox/fanout
are deferred.

## Lifecycle implemented now

`queued → planning → running → verifying → completed`, with failure and cancellation
terminal paths. Pause, approval, resume and expiration remain future work.

## Event protocol implemented now

Each event has a stable UUID, run ID, monotonically increasing per-run sequence, event type,
bounded JSON payload and timestamp. Replay is cursor-based with `after` and bounded `limit`.
The database unique constraint on (run_id, sequence) prevents duplicate sequence allocation.
The API returns persisted events; it does not invent activity events.

## API

- `POST /api/v1/runs` — submit with an `Idempotency-Key` header.
- `GET /api/v1/runs/{id}` — status and result.
- `GET /api/v1/runs/{id}/events?after=0&limit=100` — ordered event replay.
- `POST /api/v1/runs/{id}/cancel` — cooperative cancellation request.

All endpoints are local-development-only until authentication and tenant authorization are implemented.

## Verification and deferred work

Unit and persistence test sources are included under `tests/backend/` and
`tests/migrations/`, but no tests or migrations were executed by this GitHub-only
delivery environment. Verification remains `IMPLEMENTED_UNVERIFIED`.

Future scope: PostgreSQL concurrency/restart tests, event SSE tailing, worker heartbeat,
outbox/fanout, approvals, pause/resume, deadlines, retention, sandbox execution and
authenticated tenant isolation.

# Agent 03 — Backend / Agent Runtime

**Role:** FastAPI domain modules, durable task execution, model gateway and tool orchestration  
**Previous milestone:** Runtime/tool/MCP/skills/memory architecture docs delivered.  
**Current cycle:** CYCLE-03 — Durable Background Job Infrastructure  
**Status:** IMPLEMENTED_UNVERIFIED — CYCLE-03 outbox/Celery source committed; Redis/PostgreSQL runtime validation remains BLOCKED

## Implemented source scope

1. Added `AgentRun`, `RunEvent` and `RunCheckpoint` SQLAlchemy models with UUID identifiers, timestamps, state version, canonical request digest + idempotency key, lease fields, cancellation timestamp and unique per-run sequence constraints.
2. Added an explicit Alembic migration with DDL for only the three Agent Runtime tables. It no longer calls `Base.metadata.create_all` across shared metadata; downgrade touches only runtime-owned tables. Existing schema adoption is manual and requires inspection.
3. Removed schema creation from API startup. Migration is explicit and must run before serving API traffic.
4. Added a DB-polled, API-lifespan worker. It claims queued or lease-expired work, persists lifecycle events, records worker interruption, and reclaims the deterministic side-effect-free tool after lease expiry. HTTP/browser disconnect does not cancel the worker task.
5. Added a fixed typed registry with one deterministic read-only `math.add` tool. Unknown tools, extra keys and invalid values are rejected before invocation. No shell, filesystem, Docker socket, arbitrary Python or hosted LLM is available on this path.
6. Added `POST /api/v1/runs`, `GET /api/v1/runs/{id}`, ordered cursor replay at `GET /api/v1/runs/{id}/events?after=0&limit=100`, and cooperative `POST /api/v1/runs/{id}/cancel`. Idempotency retries must match the canonical request digest; different payloads return HTTP 409.
7. Added unit and SQLite persistence tests under root `tests/`. Added Alembic resources to backend image.
8. Preserved A2 inference validation/settings, existing conversation/SSE behavior, A4 frontend/Figma work, A5 knowledge models and A6 Compose ownership.

## Files created

- `backend/app/agent_models.py`
- `backend/app/agent_runtime.py`
- `backend/app/agent_tools.py`
- `backend/app/agent_worker.py`
- `backend/app/schemas_runs.py`
- `backend/app/routers/runs.py`
- `backend/alembic.ini`
- `backend/migrations/env.py`
- `backend/migrations/script.py.mako`
- `backend/migrations/versions/0001_durable_agent_runs.py`
- `tests/conftest.py`
- `tests/backend/test_agent_tools.py`
- `tests/migrations/test_agent_run_persistence.py`
- `tests/migrations/README.md`

## Files modified

- `backend/app/main.py`
- `backend/app/config.py` (added worker settings to the latest A2 version; preserved mock/local validation and URL restrictions)
- `backend/requirements.txt` (Alembic)
- `backend/Dockerfile` (copy migration resources)
- `docs/AGENT_RUNTIME.md`
- `AGENTS/AGENT-03.md`
- `AGENTS/STATUS.md`

No files deleted. No frontend or Compose files changed.

## Verification and exact status

- GitHub branch/tree/source reads: completed.
- Local `git status` / local `git diff`: unavailable; local working tree is UNKNOWN.
- `python -m pytest -c backend/pyproject.toml tests/backend tests/migrations`: NOT RUN; no checkout/runtime was available.
- `ruff check backend/app tests/backend tests/migrations`: NOT RUN.
- `python -m alembic -c backend/alembic.ini upgrade head`: NOT RUN; PostgreSQL connection unavailable.
- `docker compose config` / build / smoke tests: NOT RUN.
- Source and tests are **IMPLEMENTED_UNVERIFIED**, not TESTED_PASS.

## Remaining work and integration dependencies

- Run tests and migrations against Docker Desktop PostgreSQL; validate clean and existing databases.
- Run PostgreSQL tests for row-lock concurrency, event sequence contention, lease recovery after real process termination and cancellation races; these remain unverified in this environment.
- Add authentication and workspace/tenant authorization before exposing run APIs beyond a trusted local instance.
- The worker currently runs one poller per API process; horizontal execution is lease-coordinated but not yet production-hardened. There is no heartbeat; current deterministic tool timeout (5s) is below default lease (30s).
- SSE tail/fanout, approval, pause/resume, deadlines, retention and tool invocation audit tables remain future scope.
- A4 frontend is not yet wired to these run APIs. Coordinate typed API integration with A4.
- Agent 06 should review Dockerfile/Alembic invocation and add migration execution to the PowerShell/Docker test harness; Compose was not changed by A3.
- Agent 01 should reconcile runtime docs/traceability against the actual code and unverified tests.
- No changes were made to A2 provider implementation or A5 knowledge schema.

**Initial implementation commit SHA:** `386cec0816abdfa6fc6e92fa809ee58306a7350b`.
**CYCLE-02 integration hardening commit:** see final delivery report.


---

# CYCLE-03 — Celery / Durable Background Job Infrastructure

**Status:** IMPLEMENTED_UNVERIFIED — A3 infrastructure source committed; Redis/Celery/PostgreSQL runtime validation pending.
**Architecture contract:** docs/ADR/ADR-018-celery-observability.md (A1 accepted).

## Delivered in this cycle

- Added PostgreSQL-owned `BackgroundJob` and `OutboxMessage` records in additive Alembic revision `0002_background_jobs_outbox`.
- Added JSON-only `knowledge.ingest` submission contract with a 16 KiB payload cap, canonical digest, scoped task-name/idempotency uniqueness and a 15-minute default deadline.
- Added atomic job + outbox insertion and `POST /api/v1/jobs`, `GET /api/v1/jobs/{id}`; same-key/different-payload returns HTTP 409.
- Added optional Celery app with Redis broker only, no result backend, JSON serialization, late acknowledgement, worker-loss requeue, prefetch=1 and 240/300 second soft/hard limits.
- Added restart-safe PostgreSQL outbox dispatcher. Publish failures leave jobs queued and reschedule outbox messages with bounded backoff. Crash after publish but before outbox acknowledgement can duplicate delivery; handlers must be idempotent.
- Added a generic Celery execution wrapper and handler registry. A5 owns and must register `knowledge.ingest` in `app.knowledge.tasks`; the worker imports that module lazily.
- Dispatcher is disabled by default and starts only with `BACKGROUND_DISPATCHER_ENABLED=true`. AgentRun remains exclusively on its PostgreSQL lease worker.
- Added `/metrics` Prometheus exposition and a sanitized `/health/background` configuration signal. A6 owns scrape/exporter/dashboard and Compose wiring.

## Files created

- backend/app/jobs/__init__.py
- backend/app/jobs/models.py
- backend/app/jobs/contracts.py
- backend/app/jobs/registry.py
- backend/app/jobs/service.py
- backend/app/jobs/celery_app.py
- backend/app/jobs/tasks.py
- backend/app/jobs/dispatcher.py
- backend/app/routers/jobs.py
- backend/migrations/versions/0002_background_jobs_outbox.py
- tests/backend/test_job_contracts.py
- tests/migrations/test_background_job_persistence.py
- docs/BACKGROUND_JOBS.md

## Files modified

- backend/app/config.py
- backend/app/main.py
- backend/requirements.txt
- AGENTS/AGENT-03.md

## Contract handoffs

- A5: register an async `knowledge.ingest` handler using `register_handler("knowledge.ingest", handler)`. Signature: `async def handler(payload: dict, job_id: str) -> dict | None`. Validate stable source/scope references, reload authoritative records, use job_id as the idempotency key, own short DB transactions, and raise `RetryableJobError` only for transient failures or `PermanentJobError` for terminal domain errors. Do not hold sessions during extraction.
- A6: add opt-in Redis + Celery worker services under `workers` profile; set `BACKGROUND_DISPATCHER_ENABLED=true` only for API in that profile; keep Redis private, no host port, no Flower by default unless loopback-only. Run Alembic before worker/API job submission. Worker command: `celery -A app.jobs.celery_app:celery_app worker --loglevel=INFO --queues=knowledge`.
- A2: no provider changes required; inference calls from handlers must respect provider cancellation/deadlines and no-hosted-fallback contract.
- A1: review task API/status/error contract and health/metrics semantics during final integration.

## Verification

- GitHub source writes only. No local pytest, Ruff, Alembic/PostgreSQL, Redis, Celery worker, Prometheus scrape or Docker Desktop command was executed.
- Tests and source are IMPLEMENTED_UNVERIFIED, not TESTED_PASS.
- Existing local DBs must run the additive migration after backup; do not drop volumes.
- Security remains local-development only: job APIs have no auth/tenant authorization. Do not expose publicly.

# ADR-018 — Optional Celery Workloads and Observability

- **Status:** Accepted for CYCLE-03 implementation
- **Date:** 2026-12-20
- **Owners:** A1 architecture; A3 backend execution; A5 knowledge processing; A6 Compose/observability/QA
- **Supersedes:** None
- **Scope:** Redis, Celery, job ownership, health/readiness and Prometheus/Grafana contracts

## Context

AI-Coder has a PostgreSQL-backed durable AgentRun implementation with idempotency, leases, persisted sequenced events, replay and cancellation. Knowledge ingestion currently has a caller-owned SQLAlchemy transaction and synchronous parser/persistence primitives. The default local Compose graph is intentionally small (PostgreSQL, API and web). CYCLE-03 needs optional background processing and real monitoring without weakening AgentRun durability or making Redis mandatory for ordinary chat.

## Decision

### 1. Workload ownership

- **AgentRun remains PostgreSQL-owned.** The existing DB-polled AgentRun worker continues to claim runs through PostgreSQL leases and persist state transitions/events/checkpoints there. Celery must not enqueue, execute, retry, acknowledge, or become the source of truth for AgentRun. No dual dispatch path is allowed.
- **Celery owns independent background jobs.** The first workload is Knowledge ingestion/extraction/chunking. Future eligible workloads may include embedding/index refresh, bounded batch evaluation and retention/cleanup, but only when implemented and justified. Short request/response operations remain synchronous.
- **A3 owns the Celery application, task base/registration, broker configuration, dispatch/outbox mechanics, retry/deadline defaults and generic task status interface. A5 owns the Knowledge task body, parser lifecycle and domain persistence. A6 owns Compose services/profiles, health checks, exporters, dashboards and the Windows test workflow. A1 owns contracts and integration review.**
- Celery Beat is not part of the initial implementation. Add it only with a real recurring job and an explicit schedule/ownership decision.

### 2. Source of truth, enqueue and delivery

- PostgreSQL is canonical for durable job identity/status, Knowledge source/chunk state, AgentRun state and audit-relevant lifecycle.
- Redis is a private Celery broker/coordination dependency, not the canonical database and not the only copy of a job's status.
- Persist a job request and an outbox record in the same PostgreSQL transaction. A dispatcher publishes the outbox item to Celery and records publication. A periodic/restart-safe dispatcher must be able to retry unpublished records. This closes the database-commit/message-publish gap.
- Celery delivery is treated as **at least once**. Every task handler must be idempotent against a durable job ID and content/scope digest; duplicate delivery must not duplicate sources/chunks or repeat unsafe side effects.
- A task payload contains stable identifiers and bounded metadata, not raw prompts, file bytes, credentials, or unrestricted user-controlled serialized objects. The worker reloads authoritative data from PostgreSQL/object storage after validating scope.
- Task state transitions and sanitized failure codes/messages are committed in PostgreSQL. Do not rely on Redis result-backend retention for product-visible status.
- A worker must not hold a database transaction/session open during expensive parsing, model inference, file I/O or other long work. Use short transactions around claim/state changes and result persistence.
- Configure JSON-only serialization (task_serializer=json, result_serializer=json, accept_content=["json"]); never enable pickle. Use bounded task time limits, explicit retryable error classes, bounded retries with exponential backoff/jitter, late acknowledgement and worker-loss requeue semantics. A3 must document the selected exact values in code/config and tests rather than silently relying on library defaults.
- If Redis is unavailable, the API must not pretend a task has started. The durable request may remain queued in PostgreSQL for outbox retry, and status must say so; alternatively return a clear retryable service error if the product contract does not accept deferred dispatch. Never fall back to synchronous parsing or mock work silently.

### 3. Default and opt-in deployment

- docker compose up -d remains lightweight: PostgreSQL, API and frontend only. No Redis, Celery, Flower, Prometheus, Grafana or model download starts by default.
- --profile workers enables Redis, Celery worker and Flower. Flower is an operator interface, not the authoritative task-history store. Do not add Celery Beat until a scheduled workload exists.
- --profile observability enables Prometheus, Grafana, PostgreSQL exporter, Redis exporter and the required app/worker metric scrape targets.
- Redis, exporters, Prometheus and worker services have no public host ports. Bind Grafana and Flower to 127.0.0.1 only by default. Keep all service-to-service traffic on private Compose networks. Do not mount the Docker socket.
- Pin service images to explicit tested versions (and digests for production where practical); no unbounded latest tags for production service definitions. Keep resource limits/requests conservative and optional where platform support differs on Windows Docker Desktop.

### 4. Health and readiness

- GET /health/live means the API process/event loop is alive. It must not depend on PostgreSQL, Redis, Celery or inference.
- GET /health/ready means mandatory API dependencies are ready. For the default profile, this is PostgreSQL connectivity and required schema/version checks. Optional Redis/Celery absence must not make the default API unready.
- Inference health remains separate: /api/models/ready and /api/models/active describe provider reachability, selected mode/backend, model identity where available and loaded/ready state. Mock mode must remain explicitly labelled as demo, not a loaded model.
- Worker availability and queue health are separate operational signals (worker heartbeat/availability, queue depth/oldest age, task outcomes). Do not report the API ready as proof that an optional worker is running.
- Health responses expose sanitized component states and must not leak URLs containing credentials, environment variables, stack traces or model paths.

### 5. Metrics and dashboards

Expose Prometheus-compatible metrics from the API and worker and scrape actual exporters. Minimum application metric families:

| Area | Metric family / dimensions | Owner |
|---|---|---|
| HTTP | request total and duration histogram; method, normalized route template, status class/code | A3 |
| Inference | request total, duration, time-to-first-token, failures; mode/backend/outcome/error code | A2 |
| AgentRun | run outcomes, duration, queue age, retries, active worker count | A3 |
| Knowledge jobs | job outcomes/status, duration, retries, queue age, parser outcome | A3 + A5 |
| Database | pool checked-out/overflow/wait and PostgreSQL exporter metrics | A3 + A6 |
| Redis/Celery | Redis memory/connected clients, queue depth, active/reserved/scheduled tasks, worker availability | A3 + A6 |

Use bounded, low-cardinality labels only. Never label metrics with user/workspace/run/job IDs, prompts, filenames, source text, arbitrary exception messages or full URLs. Use normalized route templates, finite outcome/error enums and stable backend names. Histograms need documented buckets appropriate to local workloads.

Grafana dashboards must display live scraped values and visibly show No data when a metric is absent. No fabricated sample series or hardcoded operational values. Prometheus retention/storage and Grafana provisioning must be documented. Dashboards are local operator tooling, not public endpoints.

### 6. Tracing and logs

Structured logs carry request/trace/run/job IDs where available, service, environment, duration and bounded outcome/error codes. Do not log prompts, uploaded bytes, source text, Authorization headers, cookies, credentials or raw tool output by default. Trace propagation across API → dispatcher → Celery task → parser is desirable, but an OpenTelemetry collector is not a mandatory default service in this cycle.

## Consequences

- The default local experience remains independent of Redis and Celery.
- Knowledge background processing can scale independently and tolerate duplicate delivery, while PostgreSQL retains durable state.
- AgentRun keeps its already-defined lease/event/recovery semantics and does not inherit Celery broker failure modes.
- The transactional outbox and PostgreSQL job status add schema and operational work; migrations must be additive, forward-only and data-preserving.
- Optional infrastructure adds resource cost only when the owner enables the relevant profile.
- This ADR defines target contracts. It does not assert that Celery, Redis, exporters, metrics, dashboards or outbox are implemented or tested yet.

## Acceptance evidence required

- Clean and existing-database migration tests preserve conversation, AgentRun and Knowledge rows.
- Duplicate dispatch and worker crash/restart tests prove idempotent task execution and outbox recovery.
- AgentRun PostgreSQL concurrency, lease recovery, replay ordering and cancellation tests still pass without Celery involvement.
- Default Compose starts without Redis/worker/monitoring; workers and observability profiles start independently and together.
- Redis/Flower/Grafana/Prometheus/exporters are not publicly exposed; dashboard binds are loopback-only.
- Prometheus targets are healthy and dashboards show actual API, DB, Redis, Celery and worker metrics.
- Windows PowerShell acceptance runner records commands, durations, exit codes and redacted results.

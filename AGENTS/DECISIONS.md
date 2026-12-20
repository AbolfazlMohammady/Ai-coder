# Cross-Agent Decisions and Contracts

## D-001 — Main-only Git policy
All six agents work directly on `main`. Do not create branches, worktrees or PRs. Never force-push or run destructive reset/clean commands. Inspect `git status` and the recent log before editing. Commit/push only with owner authorization.

## D-002 — Local-PC-first development
The active target is the owner's personal Windows PC with Docker Desktop, not a server. Optimize for fast startup, bounded CPU/RAM, minimal background services and a clear CPU-only fallback. GPU support is optional and must be explicitly enabled only when present.

## D-003 — No mandatory hosted LLM
Default inference must be self-hosted. External paid providers are not required and cannot be silently selected as fallback. An OpenAI-compatible protocol is allowed only as a local transport contract.

## D-004 — One canonical test directory
All test code, fixtures, compose overrides and test documentation created by agents must live under `tests/`. Production tests may invoke backend/frontend commands, but their orchestration entry point is in this directory. Generated output belongs in `tests/results/` and must not contain secrets.

## D-005 — Evidence-based status
Writing code is not proof of working behavior. Use `IMPLEMENTED_UNVERIFIED` until the owner provides local Docker test output or a real CI run passes. Record failing output; do not hide or overwrite it.

## D-006 — Frontend / Figma
A4 (Frontend / Product Design) is the owner of Figma-related design work. Figma is an optional design collaboration/reference tool, not a runtime dependency. The app must remain buildable without Figma credentials or plugin connectivity.

## D-007 — Resource-conscious Compose
Do not start PostgreSQL, Redis, multiple inference engines, browser automation, observability stacks and workers all by default. Use Compose profiles and service dependency boundaries. The default development command should start only the minimal services needed for the current milestone. No model download on startup.

## D-008 — Cross-agent ownership
A1 owns architecture/contracts; A2 owns inference/model runtime; A3 owns backend/agent execution; A4 owns frontend; A5 owns memory/files/multimodal; A6 owns Compose/security/test harness. Changes to shared API or database contracts require a decision note and coordinated updates.


## D-012 — Migration-first schema evolution (A3; CYCLE-02)

All persistent schema changes use Alembic revisions. Startup must not mutate production schema with Base.metadata.create_all. Existing local installations require a documented, forward-only baseline/adoption path preserving data; dropping volumes is not migration. A3 owns migration code; A1 owns the contract. Acceptance: upgrade from empty DB and documented existing schema; tests under root tests/migrations/.

## D-013 — Durable run and event envelope (A3; CYCLE-02)

A run is persisted independently of HTTP/SSE lifetime. Minimum run contract: UUID run_id; optional owner/workspace/conversation IDs; explicit state; state_version; idempotency key; created/updated timestamps; cancellation status; attempt/lease fields when workers are introduced. Each event has event_id, run_id, strictly increasing per-run sequence, schema event_version, typed event_type, timestamp and JSON payload. Persist before publish; replay is ordered and deduplicated by sequence. Terminal states cannot silently restart. SSE is a projection; disconnect does not cancel the underlying task. A3 owns implementation; A4 consumes published schema only.

## D-014 — Provider and tool execution boundary (A2 + A3; CYCLE-02)

A2 owns model transport/capabilities; A3 owns orchestration/tool execution. Adapter capabilities and normalized errors must be explicit, not inferred from OpenAI-compatible HTTP. The baseline distinguishes text deltas from typed tool-call parts, vision/image parts, embeddings, usage, finish reasons and cooperative cancellation. Unsupported capabilities fail explicitly. Model output is an untrusted proposal and must be schema/policy validated against a registered tool before invocation. Never invoke tools by parsing arbitrary assistant prose. Mocks are deterministic test fixtures, not production providers.

## D-015 — Sandbox is a separate trust boundary (A3 + A6; CYCLE-02)

Neither API nor worker executes model-generated shell in its own container or on the Windows host. Future coding execution requires separately supervised disposable non-root sandbox, narrowly scoped workspace mounts, no Docker socket/privileged mode, resource/time/output quotas and network disabled by default. A Compose profile/container alone is not proof of isolation. A6 owns Compose/security; A3 owns orchestration; A1 owns contract.

## D-016 — Root tests directory is canonical (all agents)

D-004 applies to maintained tests, fixtures, compose overrides and test documentation created/migrated in CYCLE-02. Files belong under root tests/, organized by domain (tests/model/, tests/backend/, tests/memory/, tests/files/, tests/frontend/, tests/migrations/). Runtime output is tests/results/ and must be ignored/redacted. Existing backend/tests/ files are legacy debt; owners coordinate migration without duplicate test collection or broken imports. A1 does not relocate implementation-owned tests.

## D-017 — Readiness is dependency-scoped (A2 + A6)

/health/ready currently proves DB reachability only, not model-server health or generative capability. Keep process liveness, DB readiness and inference health distinct. Chat must surface clear local-runtime unavailable errors and never silently use remote fallback. A2 owns provider health; A6 owns Compose health dependencies and smoke validation.


## D-018 — CYCLE-03 optional Celery workloads and observability (A1)

- Keep the default Compose graph limited to PostgreSQL, API and web. Redis, Celery worker, Flower, Prometheus, Grafana and exporters are opt-in profiles.
- Keep AgentRun on its existing PostgreSQL polling/lease worker. Celery must not own AgentRun enqueue, execution, retry, acknowledgement, status or event history.
- Use Celery first for Knowledge ingestion. PostgreSQL owns durable job/source/chunk status; Redis is a broker only. A3 owns task infrastructure and transactional outbox; A5 owns Knowledge task/domain processing; A6 owns Compose, metrics exporters, dashboards and Windows QA.
- Use a PostgreSQL transactional outbox to bridge job commit and broker publication. Treat delivery as at-least-once and require idempotent handlers keyed by durable job ID and content/scope digest.
- Use JSON-only task serialization; bounded payloads, deadlines, retry classes/counts, backoff/jitter and short database transactions are explicit requirements. Celery Beat is deferred until a real scheduled job exists.
- Keep process liveness, mandatory DB readiness, inference readiness and optional worker/queue availability as separate signals. Missing optional workers must not make default API readiness fail.
- Metrics and dashboards use actual measurements and low-cardinality labels only. No user/job identifiers, prompt/file contents, arbitrary exception labels or fabricated values.
- Keep Redis/exporters/Prometheus/workers private; Flower/Grafana bind to 127.0.0.1 by default; never mount Docker socket; pin production service images.
- Detailed contract and acceptance evidence: docs/ADR/ADR-018-celery-observability.md.

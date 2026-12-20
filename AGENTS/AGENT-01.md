# Agent 01 — CTO / Architecture

**Role:** System architecture, cross-agent contracts and integration review  
**Previous cycle:** CYCLE-02 — Final Integration & Acceptance Review  
**Current cycle:** CYCLE-03 — Product UX, Background Infrastructure & Observability  
**Status:** IMPLEMENTED_UNVERIFIED (architecture contract documented; implementation is pending)  
**Reviewed:** 2026-12-20

## CYCLE-03 assignment completed

A1 reviewed the latest available GitHub main source and CYCLE-02 decisions, then defined the CYCLE-03 cross-agent contract before implementation.

### Current main baseline inspected

- Latest source commit at review start: 35273e64a2d0f8e93d72dd938fa7dc61eb62681e (fix(compose): attach postgres to application network).
- The latest change attaches PostgreSQL to the app network; it does not add Redis/Celery or monitoring.
- Default Compose graph remains db, api and web. Optional inference profiles remain separate. The API settings default to INFERENCE_MODE=mock and agent_worker_enabled=true.
- AgentRun is implemented as PostgreSQL-persisted runs/events/checkpoints with idempotency digest, leases, replay and cancellation; its worker is started from API lifespan and polls PostgreSQL.
- Knowledge ingestion is currently synchronous service logic with caller-owned SQLAlchemy transaction, scope-filtered source/chunk persistence and lexical retrieval. No Celery task or durable background job/outbox was found.
- Model endpoints expose /api/models/active and /api/models/ready. /health/live is process liveness; /health/ready checks PostgreSQL only.
- Existing docs still described Redis, workers and monitoring as absent. CYCLE-03 contract sections now supersede those older current-state statements without claiming the new services are implemented.

### Architecture decisions

1. **AgentRun stays PostgreSQL-owned.** Celery will not become a second queue or persistence owner for AgentRun. Preserve leases, idempotency, sequenced persisted events, replay, cancellation and recovery.
2. **Celery first handles Knowledge ingestion.** A3 owns Celery app/configuration, task registration, outbox/dispatcher, generic job status interface and retry/deadline policy. A5 owns Knowledge task logic, parser states and domain persistence.
3. **Transactional outbox is required.** Persist job + outbox in one PostgreSQL transaction; a restart-safe dispatcher publishes to Redis and retries unpublished rows. Celery delivery is at-least-once; handlers must be idempotent.
4. **PostgreSQL remains canonical.** Redis is broker/coordination only. Product-visible job status and sanitized errors must be persisted in PostgreSQL, not solely in Redis result backend.
5. **Default remains lightweight.** docker compose up -d remains db + api + web. workers and observability profiles are opt-in. No Beat until a real scheduled workload exists.
6. **Security and monitoring:** JSON-only task serialization, bounded payloads/retries/deadlines, short DB transactions, no Docker socket, private service networking, loopback-only Flower/Grafana and pinned service images.
7. **Health signals are independent:** API liveness, mandatory DB readiness, model readiness and optional Celery worker/queue health must not be conflated.
8. **Metrics are real and low-cardinality:** no IDs or user content as labels, no fabricated dashboard series.

### Ownership boundaries

- A1: architecture, ADR, cross-agent contracts, roadmap and final integration review.
- A2: inference/model health and inference metrics; preserve mock/local separation.
- A3: Celery app, Redis broker config, task infrastructure, transactional outbox, generic durable job status, retries/deadlines and backend metrics. Keep AgentRun on PostgreSQL worker.
- A4: frontend interaction audit, theme and chat UX; consume only published API/health contracts.
- A5: Knowledge Celery handler, parser lifecycle/status, idempotency, scope and transaction behavior.
- A6: Compose profiles, Redis/Celery/Flower/Prometheus/Grafana/exporters, image pins, network/port restrictions, metrics scrape config and PowerShell harness.

### A1-owned files changed

- docs/ADR/ADR-018-celery-observability.md (new)
- docs/ARCHITECTURE.md
- docs/IMPLEMENTATION_ROADMAP.md
- docs/OPERATIONS.md
- docs/SECURITY.md
- docs/DEPLOYMENT.md
- AGENTS/DECISIONS.md
- AGENTS/AGENT-01.md
- AGENTS/STATUS.md

No production Python/TypeScript, Compose, migrations, tests, frontend/Figma or other agent task ledger was modified.

## Verification boundary

- GitHub main/source inspection was performed through the connected GitHub integration.
- The repository does not expose a local checkout, PowerShell shell or Docker Desktop to this A1 execution context.
- Local git status/fetch, docker compose config/up, backend pytest, Ruff, frontend tests/build, Prometheus scrape and browser review were not executed by A1.
- Local working-tree status is UNKNOWN; GitHub main source inspection is not equivalent to git status in the owner's clone.
- No CYCLE-03 runtime service or test is marked TESTED_PASS.
- Current CYCLE-03 status: architecture contract is documented as IMPLEMENTED_UNVERIFIED; A3/A5/A6 implementation and A2/A4 product work remain pending their ordered assignments.

## CYCLE-02 historical handoff

The CYCLE-02 review remains documented in the previous ledger history and shared status. Its acceptance blockers (Windows/Docker startup, model wiring, PostgreSQL migration/recovery tests, A4 production build/browser review, A5 pytest execution and A6 harness) must not be silently treated as resolved by this architecture-only CYCLE-03 commit.

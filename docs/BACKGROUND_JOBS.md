# Background Jobs — CYCLE-03

**Status:** Infrastructure source implemented; PostgreSQL/Redis/Celery execution remains IMPLEMENTED_UNVERIFIED.

## Ownership and delivery

- AgentRun remains on its PostgreSQL lease/polling worker. Celery does not enqueue, execute or retry AgentRun.
- Celery initially accepts only `knowledge.ingest`; the A5-owned handler is imported lazily from `app.knowledge.tasks`.
- PostgreSQL stores `BackgroundJob` and `OutboxMessage`. The API creates both in one transaction. Redis is the Celery broker only; Celery result backend is disabled.
- Outbox delivery is at-least-once. A crash after publish but before `published_at` commits may duplicate delivery. Handlers MUST be idempotent by durable job ID and content/scope digest.
- Payloads are JSON-only, max 16 KiB, and must contain stable references—not file bytes, source text, prompts, credentials or arbitrary serialized objects.
- API transaction ends before execution. A5 handlers own short transactions and must not hold sessions during extraction.
- Authentication and tenant authorization are absent. These APIs are local-development only.

## API

`POST /api/v1/jobs` (202):
```json
{"task_name":"knowledge.ingest","payload":{"source_id":"UUID","scope_type":"project","scope_id":"local-project"},"idempotency_key":"caller-generated-stable-key"}
```
Same task + key + canonical payload returns the existing job; a different payload returns 409. Unknown tasks, non-JSON values, NaN/Infinity and payloads over 16 KiB are rejected. The endpoint persists a queued job and outbox row; it does not claim Redis accepted it.

`GET /api/v1/jobs/{id}` returns PostgreSQL status, attempts, timestamps, bounded result JSON and sanitized errors. Redis result retention is not used.

Knowledge ingestion is submitted through `POST /api/v1/knowledge/sources` with `scope_type`, `scope_id`, `filename`, `media_type`, `sha256`, `size_bytes`, and exactly one of extracted `text` or base64 `content_base64`. The route stages text or original file bytes in `knowledge_sources.pending_text` / `pending_content` and submits a payload containing only `source_id`, `scope_type` and `scope_id`. For file bytes, the worker invokes the existing bounded extraction pipeline before chunking. The caller receives both source and job IDs. This route is local-only until authenticated scope authorization and production object storage/upload controls are implemented; it never accepts arbitrary filesystem paths.

## Celery policy

- JSON task/result serializers, JSON-only accepted content, no pickle.
- Late acknowledgement, reject/requeue on worker loss, prefetch multiplier 1.
- Soft/hard limits: 240/300 seconds. PostgreSQL max attempts: 4; retries use bounded exponential delay.
- Outbox dispatcher is disabled by default; A6 enables it only in the opt-in workers profile.
- Broker unavailable: outbox remains unpublished and is rescheduled; job remains queued. No synchronous parsing or hosted fallback.
- No Celery Beat and no AgentRun Celery queue.

## Worker startup

A6 owns Compose worker profile. Command after Redis and A5 handler integration:
```sh
celery -A app.jobs.celery_app:celery_app worker --loglevel=INFO --queues=knowledge
```
Set `BACKGROUND_DISPATCHER_ENABLED=true` for API only when workers profile is enabled. Default Compose remains unchanged.

## Metrics and health

`/metrics` exposes API request totals and latency histograms with method, normalized route template and status-class labels. IDs, content and full URLs are never labels. Worker metric families are declared; A6 owns scrape/exporters/dashboards. `/health/live`, `/health/ready` and `/health/background` are distinct; background health reports configuration only, not worker liveness.

## Migration

Run `python -m alembic -c backend/alembic.ini upgrade head` after backing up an existing DB. Revision `0002_background_jobs_outbox` creates only the two A3-owned tables. Revision `0003_knowledge_ingestion_staging` creates any missing Knowledge source/chunk/memory tables (preserving pre-existing tables) and adds nullable transient `pending_text` and `pending_content` columns to Knowledge sources. Both revisions are additive; neither alters AgentRun or conversation data.

## Verification

This GitHub-only session cannot execute pytest, Ruff, PostgreSQL, Redis, Celery or Docker Desktop. Status remains IMPLEMENTED_UNVERIFIED.

# AI-Coder Operations Guide

**Status:** Operational runbook for current prototype and target platform.  
**Reviewed:** 2026-12-20

## Current operational truth

Compose currently includes web, API, PostgreSQL and optional inference engines. Redis, workers, sandbox, object storage, reverse proxy and monitoring stack are not runnable services in this checkout.

The API exposes `/health/live` and `/health/ready`. Readiness currently checks database connectivity; it does not prove model or future worker health.

## Common commands

```bash
docker compose config
docker compose up --build -d
docker compose ps
docker compose logs --tail=200 api
docker compose logs --tail=200 web
docker compose logs --tail=200 db
docker compose down
```

For inference, enable one profile such as `--profile cpu`, `--profile vllm`, or `--profile sglang`. Ensure model artifacts and host GPU configuration exist first.

## Health signals

| Component | State | Signal |
|---|---|---|
| Web | Compose service | Container and HTTP check |
| API | Compose service | `/health/live`, `/health/ready` |
| PostgreSQL | Compose service | `pg_isready`, API readiness |
| llama.cpp | Optional profile | Runtime health and model list |
| vLLM/SGLang | Optional GPU profiles | Server health/logs and model list |
| Ollama | Optional developer profile | Local service readiness |
| Redis/worker/sandbox | Not present | Add separate health/readiness when implemented |
| OTel/metrics | Not present | Add instrumentation and deployment |

Keep liveness as process health. Readiness should eventually include mandatory database/worker dependencies; model readiness should be separately reported.

## Observability contract

Instrument API → run worker → model adapter → tool → sandbox with OpenTelemetry trace context.

Structured log fields: timestamp, severity, service, environment, request/trace/span IDs, run/conversation/workspace IDs, model profile, tool ID, duration and outcome.

Never log secrets, Authorization headers, cookies, full prompts, source files, uploaded content or raw tool output by default.

Required metrics:
- Request count, latency and error rate.
- Time to first token and output tokens/sec.
- Inference queue depth, model load time, GPU utilization/VRAM when exposed.
- Agent queue depth/oldest age, active runs, retries, cancellations and terminal outcomes.
- Tool latency, outcomes and permission denials.
- Sandbox CPU, memory, disk, process count and timeout/kill events.
- Database pool/query latency and upload/parser/storage metrics.

No metric values are claimed here.

## Incident triage

### API unavailable
1. Inspect `docker compose ps` and API logs.
2. Check database health and connection URL.
3. Verify liveness and readiness separately.
4. Roll back only after preserving DB backup and checking migration compatibility.

### Model unavailable
1. Confirm the intended single inference profile is active.
2. Inspect runtime logs and model artifact path.
3. Verify model ID and chat template.
4. Check host RAM/VRAM and GPU visibility.
5. Query the private runtime model/health endpoint from inside Compose.
6. Never expose inference ports publicly as a workaround.

### Database issue
1. Inspect PostgreSQL logs and volume mount.
2. Check disk and credentials.
3. Snapshot before repair.
4. Never use `docker compose down -v` unless data destruction is intended.

### Suspected secret exposure
1. Revoke/rotate the affected credential.
2. Preserve audit metadata without copying secret material.
3. Identify source, log, image and artifact copies.
4. Remove from active configuration; history rewriting requires owner approval.
5. Review access logs and downstream use.

## Backup and restore

Back up PostgreSQL before schema changes and on a regular schedule. Store encrypted backups outside the application host. Test restoration into an isolated database and verify constraints and readiness.

Model weights are external artifacts with recorded revision/hash. Keep them on persistent storage, document reacquisition, and never commit weights to Git.

## Upgrade procedure

1. Read release notes for API, DB, frontend, serving engine and model.
2. Check migration compatibility and back up DB.
3. Pin new container versions.
4. Validate with `docker compose config`.
5. Deploy to a test environment and run smoke/integration tests.
6. Observe errors, latency, memory and GPU headroom.
7. Promote only after rollback and restore paths are validated.

## Capacity reporting

Record CPU, RAM, free disk, GPU/VRAM, driver/CUDA, model revision, quantization, engine/image digest, context, concurrency, TTFT, tokens/sec, peak memory, error rate and task success.

No benchmark numbers are present until captured from a reproducible run on identified hardware.

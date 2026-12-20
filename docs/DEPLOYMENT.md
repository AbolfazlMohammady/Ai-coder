# AI-Coder Deployment Guide

**Status:** Operational target and current-state guide. This document distinguishes committed Compose configuration from services that are not implemented yet.
**Reviewed:** 2026-12-20
**Branch:** main

## 1. Current deployment baseline

The repository currently contains:
- React/Vite web image.
- FastAPI API image.
- PostgreSQL 17 with a persistent named volume and health check.
- Optional inference profiles in `compose.yaml`: `cpu` (llama.cpp), `vllm`, `sglang`, and `ollama`.
- Private Compose inference network; inference server ports are not published to the host.
- A local-first `.env.example` with no paid-provider account key.

The following are architectural targets, not currently runnable Compose services: Redis, durable worker, sandbox supervisor/runtime, S3-compatible object store, reverse proxy/TLS, Prometheus/Grafana, and OpenTelemetry collector. Do not treat their diagrams as proof of deployment.

The repository does not yet provide authentication or tenant isolation. Do not expose this deployment to untrusted users or the public internet.

## 2. Prerequisites

- Docker Engine/Desktop with the Compose v2 plugin.
- Disk space for PostgreSQL and model artifacts.
- For GPU profiles: compatible host driver, container runtime integration, GPU and serving-engine/model combination.
- For CPU profile: a GGUF model compatible with the selected llama.cpp build.

Check the environment before selecting a model:

```bash
docker version
docker compose version
docker info
uname -a
lscpu
free -h
lsblk -o NAME,SIZE,TYPE,FSTYPE,MOUNTPOINTS
df -h
nvidia-smi
```

On NVIDIA hosts, verify GPU passthrough separately using an image compatible with the host driver. A working Docker installation does not imply GPU support.

## 3. Configure local-first environment

```bash
cp .env.example .env
```

On Windows PowerShell:

```powershell
Copy-Item .env.example .env
```

Change `POSTGRES_PASSWORD` before using persistent data. Keep `.env` out of Git. The default `LLM_API_KEY=local-inference` is an internal placeholder for local serving, not an account credential. No external API key is required by the intended local profile.

### CPU / llama.cpp

1. Download a model from its official publisher and review the exact model license and usage conditions.
2. Place the GGUF file under `models/gguf/`.
3. Set `MODEL_FILE` in `.env` to the exact filename.
4. Choose a context length and GPU offload setting appropriate to actual RAM/VRAM.
5. Start:

```bash
docker compose --profile cpu up --build -d
docker compose ps
docker compose logs -f llama-cpp api
```

The example default filename is a placeholder. The container will not download model weights automatically. Startup is not expected to succeed until a valid model file exists.

### vLLM

Only select this profile after confirming the hardware, driver, runtime, and exact model are supported by the pinned vLLM version. The current example uses a configurable image tag and is not a production pin.

```bash
docker compose --profile vllm up --build -d
docker compose logs -f vllm api
```

### SGLang

```bash
docker compose --profile sglang up --build -d
docker compose logs -f sglang api
```

### Ollama development profile

```bash
docker compose --profile ollama up -d
docker compose logs -f ollama
```

Pull models explicitly using the local Ollama CLI/API after the server is ready. Do not use cloud endpoints for a local-only deployment.

Only one inference profile should normally be started on a single GPU host at a time unless device memory is explicitly partitioned.

## 4. Verify startup

```bash
docker compose ps
docker compose logs --tail=200 api web db
```

Check:
- Web UI: `http://localhost:8080` unless `WEB_PORT` is changed.
- API liveness: `http://localhost:8000/health/live` from an authorized local network/container context.
- API readiness: `http://localhost:8000/health/ready`.
- Model availability from the API container against the configured internal `LLM_BASE_URL`.

The current Compose file publishes the web UI only. Do not publish the model server, PostgreSQL, or internal infrastructure directly.

## 5. Data and volumes

Current named volumes:
- `postgres_data`: PostgreSQL data.
- `huggingface_cache`: Hugging Face model cache for vLLM/SGLang profiles.
- `ollama_data`: Ollama data.

Current bind mount:
- `./models/gguf`: read-only llama.cpp model files.

Back up PostgreSQL before upgrades and destructive commands. Example logical backup:

```bash
docker compose exec -T db pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB" > ai-coder-db.sql
```

Restore into a separately verified database using `psql`; validate the result before directing application traffic to it.

`docker compose down -v` deletes named volumes and is destructive. Use only when intentionally erasing local persistent data.

## 6. Production deployment blockers

Before internet-facing or multi-user production:
1. Implement authentication, secure sessions and workspace authorization.
2. Add ownership columns, scoped queries and tenant-isolation tests for every tenant-owned row.
3. Replace startup `create_all` with versioned Alembic migrations and a controlled migration job.
4. Configure secret injection and rotate database credentials; do not commit secrets.
5. Add a hardened reverse proxy with TLS, security headers, request-size/time limits and explicit routing.
6. Add rate limiting, upload validation, SSRF protections and audit logging.
7. Add Redis and a durable worker with persisted run events, leases, cancellation and restart recovery.
8. Add an isolated sandbox service. Never mount Docker socket or host root into API/agent containers.
9. Add backup/restore drills, monitoring and alerting.
10. Pin container images by release/digest and run vulnerability/license review.

Do not claim production readiness until these gates are implemented and tested.

## 7. Troubleshooting

- **llama.cpp exits immediately:** verify `MODEL_FILE`, mount path, file permissions, GGUF compatibility and memory.
- **Model endpoint unreachable:** check Compose profile, internal network, service health, URL and port. Model ports are intentionally not public.
- **vLLM/SGLang GPU error:** inspect `nvidia-smi`, Docker GPU visibility, supported CUDA/driver matrix, image version and model architecture support.
- **Model loads but chat fails:** verify `LLM_BASE_URL`, `LLM_MODEL`, tokenizer/chat template and endpoint compatibility.
- **Database not ready:** inspect `db` logs, credentials and volume state. Do not delete the volume as a first troubleshooting step.
- **Slow output:** record TTFT, tokens/sec, context length, concurrency, peak VRAM/RAM and engine/model versions before changing configuration.

## 8. Recovery expectations

Current app state is persisted in PostgreSQL. There is no durable asynchronous agent-run runtime yet, so long-running agent recovery after worker restart is not currently applicable. Browser chat streaming is request-bound in the current implementation.

When durable runs are implemented, recovery must be exercised by killing/restarting a worker during a task and verifying event replay, lease expiry, idempotent retry and final-state correctness.
## 9. CYCLE-03 optional profiles (implementation target)
## 9. CYCLE-03 optional profiles (implementation target)

This section defines the intended workflow after A3/A6 implementation. The current Compose source must be inspected before assuming these profiles exist; this documentation alone does not make them runnable.

Default:

```powershell
docker compose up -d
```

Optional background jobs:

```powershell
docker compose --profile workers up -d
```

Optional workers plus monitoring:

```powershell
docker compose --profile workers --profile observability up -d
```

Expected profile membership:
- workers: private Redis broker, Celery worker and Flower; no Celery Beat until a real recurring job exists.
- observability: Prometheus, Grafana, PostgreSQL exporter, Redis exporter and application/worker metric scrape targets.

Security and resource requirements:
- Keep Redis, worker, Prometheus, exporters and database unexposed on host ports. Flower and Grafana bind to 127.0.0.1 only.
- Do not mount Docker socket. Keep optional service networks private and dependencies explicit.
- Pin service images to tested versions; production definitions should use immutable digests where practical. Unbounded latest tags are not acceptable.
- Do not reserve GPU or download model weights in the default graph. Do not start workers/monitoring by default.
- Document resource limits and retention settings; verify Windows Docker Desktop compatibility rather than assuming Linux-only Compose options work.

Operational semantics:
- PostgreSQL is authoritative for job state and transactional outbox. Redis is only the Celery broker.
- AgentRun stays on its PostgreSQL lease/event worker and is not moved to Celery.
- Knowledge ingestion is the first Celery task family. Tasks are at-least-once and idempotent; failure/status is persisted in PostgreSQL.
- Validate profiles with Compose config, clean startup, worker restart/redelivery and actual Prometheus scrape tests before marking them accepted.

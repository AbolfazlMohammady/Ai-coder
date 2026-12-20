# Full Development Environment

The lightweight default Compose graph remains PostgreSQL, API and frontend. Redis, Celery, Flower and observability are opt-in so normal chat development does not start extra services.

## Windows PowerShell — one command

From the repository root on `main`:

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\scripts\start-full-dev.ps1
```

The script:
1. Refuses to run outside `main` and refuses to overwrite a dirty working tree.
2. Fetches and fast-forwards `origin/main` (unless `-SkipGitUpdate` is explicitly supplied).
3. Creates `.env` from `.env.example` only when it does not exist. Generated local passwords stay in the ignored `.env`; an existing `.env` is preserved.
4. Validates the merged Compose configuration.
5. Starts the full development profile. PostgreSQL health gates the one-shot Alembic migration service; API and Celery worker wait for successful migration completion.
6. Waits for API, frontend, Redis, Celery worker, Flower, Prometheus and Grafana readiness.

Useful variants:

```powershell
# Use the current local checkout without contacting GitHub
.\scripts\start-full-dev.ps1 -SkipGitUpdate

# Reuse already-built images
.\scripts\start-full-dev.ps1 -NoBuild

# Allow slower first-time image downloads
.\scripts\start-full-dev.ps1 -StartupTimeoutSeconds 600
```

The script never runs `docker compose down -v`, never deletes named volumes, and never resets or cleans Git state. If GitHub DNS is unavailable, the default run stops rather than pretending it updated the checkout. Use `-SkipGitUpdate` only when you intentionally want to run the current local revision.

## Services

| Service | Local URL / purpose |
|---|---|
| Frontend | http://localhost:8080 |
| API | http://localhost:8000/docs (loopback only); health: `/health/ready`, metrics: `/metrics` |
| PostgreSQL | Private Compose network; persistent named volume |
| Redis | Private Compose network; persistent named volume |
| Celery worker | `knowledge` queue; PostgreSQL remains the durable job-status source |
| Flower | http://localhost:5555 |
| Prometheus | http://localhost:9090 |
| Grafana | http://localhost:3000 (default user `admin`; password in `.env`, fallback `local-dev-admin`) |

Frontend, API, Flower, Prometheus and Grafana are bound to loopback. Redis and exporters have no published host ports. No Docker socket is mounted. Prometheus retains seven days of local metrics. Grafana provisions a Prometheus datasource and an AI-Coder overview dashboard.

## Automatic migrations

The `migrate` one-shot service runs:

```powershell
python -m alembic -c /app/alembic.ini upgrade head
```

It waits for PostgreSQL health. API and Celery worker wait for `migrate` to complete successfully. A failed migration prevents those dependent services from starting. The startup script removes only the previous one-shot migration container before Compose recreates it; it does not remove database data.

For a manual migration invocation inside the running Compose project:

```powershell
docker compose -f compose.yaml -f compose.full-dev.yaml --profile full-dev run --rm migrate
```

## Inference mode

Full development starts with explicit deterministic mock inference. The mock response is a demo, not an LLM. No model is downloaded and no hosted provider is used. To use a real local model, configure a supported local runtime and operator-supplied model artifacts separately.

## Verification status

The Compose overlay, PowerShell workflow and monitoring provisioning are committed implementation. They still require execution on the owner's Windows + Docker Desktop machine. Do not mark the stack `TESTED_PASS` until Compose config, migrations, all service health checks, and a real Knowledge ingestion job have been run successfully.

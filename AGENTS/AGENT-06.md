# Agent 06 — DevOps / Security / QA

**Role:** Docker Desktop experience, secure execution, test orchestration and reliability  
**Previous milestone:** Security/deployment/operations/testing documentation delivered (reported; docs exist).  
**Current cycle:** CYCLE-02 — One-Command Windows Test Harness + Lightweight Docker Profile  
**Status:** IN_PROGRESS

## Findings
- Compose has PostgreSQL, API and frontend in the default service graph.
- llama.cpp is opt-in via `--profile cpu`; GPU engines and Ollama have separate profiles.
- Default model filename is a placeholder; normal `docker compose up` does not start a configured real local model.
- No canonical root `tests/run-tests.ps1` was found.
- No verified Docker Desktop build/test result has been provided.

## CYCLE-02 tasks
1. Create `tests/run-tests.ps1` as the single PowerShell test entry point. Run all safe checks and continue collecting results after a failure; return non-zero if any required step fails.
2. Create `tests/run-tests.sh` only if useful for parity; PowerShell remains primary owner workflow.
3. Run Compose config validation; backend tests; Ruff if configured; frontend `npm ci`/build; deterministic mock-inference smoke tests; optional local llama.cpp smoke test when model file exists.
4. Add a low-resource development Compose profile/override. Make CPU/test path explicit, do not start several inference services together, do not download models on start, do not reserve GPU by default.
5. Add container/resource limits where Compose platform supports them; avoid non-portable Linux-only settings in the default Windows profile.
6. Ensure `tests/results/` is gitignored for raw local logs, while sample schema/readme remain tracked. Sanitize machine details and redact secrets.
7. Audit non-root user, mount scope, network isolation, published ports and Docker socket. Report any risks that cannot be fixed in this cycle.
8. Add deterministic test fixtures under `tests/`; never rely on a remote commercial LLM.

## Acceptance criteria
- One command `./tests/run-tests.ps1` works from repo root in PowerShell.
- It records exact commands, start time, durations, exit codes, pass/fail/skip.
- It produces `tests/results/latest-summary.json` and `latest.log` locally.
- Exit code is non-zero when a required check fails.
- Docker config validates; clean CPU/mock profile starts without cloud key or model downloads.
- Execution results are recorded honestly; source creation is not test success.

Main only. No branches/worktrees/PRs/force push/destructive reset/clean. Preserve local owner changes; commit/push only when authorized.

---

## CYCLE-03 — Full Development Stack Integration

**Status:** IMPLEMENTED_UNVERIFIED — Compose overlay, migration gate, monitoring provisioning and Windows startup script committed; Windows/Docker execution has not yet been performed.

### Delivered files

- `compose.full-dev.yaml` — opt-in `full-dev` profile for Redis, Celery worker, Flower, Prometheus, Grafana, PostgreSQL exporter, Redis exporter and a one-shot Alembic migration service.
- `scripts/start-full-dev.ps1` — main-only Windows workflow: safe fetch/fast-forward, local .env bootstrap, Compose config validation, migration container recreation, full stack build/start and readiness probes.
- `infra/prometheus/prometheus.yml` — API, PostgreSQL and Redis scrape targets.
- `infra/grafana/provisioning/datasources/prometheus.yml` — provisioned Prometheus datasource.
- `infra/grafana/provisioning/dashboards/dashboards.yml` and `infra/grafana/dashboards/ai-coder-overview.json` — provisioned local overview dashboard.
- `docs/FULL_DEVELOPMENT.md` — operator instructions and verification boundary.

### Runtime contract

- Default `docker compose up -d` remains lightweight and unchanged.
- Full stack is opt-in through `docker compose -f compose.yaml -f compose.full-dev.yaml --profile full-dev up -d --build`.
- PostgreSQL health gates Alembic `upgrade head`; API and Celery worker wait for successful migration completion.
- PostgreSQL remains the durable job-status source; Redis is only the broker. The existing PostgreSQL AgentRun worker remains separate from Celery.
- Flower, Prometheus and Grafana bind to loopback. Redis and exporters have no published host ports. No Docker socket is mounted.
- Startup uses explicit deterministic mock inference. It does not download model weights or contact a hosted LLM.
- The script does not use destructive Git operations or delete named volumes. It refuses to pull over local working-tree changes.

### Verification

- Source files and Compose contracts were reviewed through GitHub.
- PowerShell execution, Docker Compose config, image pulls/builds, Alembic upgrade, service health, Prometheus scrape health, and an end-to-end Knowledge ingestion job are **NOT RUN** in this environment.
- Do not mark the stack `TESTED_PASS` until the owner runs `scripts/start-full-dev.ps1` on Windows + Docker Desktop and confirms all probes plus a Knowledge ingestion job.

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
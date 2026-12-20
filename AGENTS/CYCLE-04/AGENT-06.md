# CYCLE-04 Assignment — Agent 06 (DevOps / Docker / Security / QA)

**Mission:** make Windows + Docker Desktop support deterministic mock development and explicitly configured local inference without automatic weight downloads or unexpected heavy defaults.

## Read first
Follow AGENTS/CYCLE-04/README.md and AGENTS/PROMPTS/AGENT-06.md. Inspect latest main, compose.yaml, compose.full-dev.yaml, .env.example, Dockerfiles, scripts, infra and root tests.

## Deliverables
1. Preserve the successful full-dev workflow and safe Git behavior. Do not break scripts/start-full-dev.ps1 or remove named volumes.
2. Coordinate with A2 and design explicit Compose modes: deterministic mock (full-dev default), opt-in CPU llama.cpp using operator-supplied GGUF, and optional GPU runtimes only when host compatibility and owner intent are explicit.
3. Ensure full-dev does not hard-code mock in a way that prevents local mode. Document/test environment precedence. Local mode must target a private Compose inference service, never a hosted endpoint.
4. Validate model artifact existence/readability before CPU runtime start; fail clearly if missing. Never download weights automatically.
5. Keep inference containers private. Publish only web/API and loopback operator tools as needed. No Docker socket, privileged mode or broad host mounts.
6. Keep default startup resource-conscious. Redis/Celery/Flower/Prometheus/Grafana remain opt-in unless owner explicitly chooses full-dev. Do not start multiple inference engines together.
7. Extend/create tests/run-tests.ps1 as the single PowerShell acceptance entry point. Continue after independent failures, capture sanitized command/duration/exit-code results under ignored tests/results/, and return nonzero for required failures.
8. Include Compose config, backend tests/lint, frontend tests/build, deterministic mock chat smoke test, model readiness and optional real generation only when an operator supplied a model.
9. Audit secrets, ports, networks, image tags, volume persistence, healthchecks and graceful shutdown. Do not claim dashboards show real metrics unless targets scrape actual values.
10. Document exact PowerShell commands for mock and local modes. Mark owner-run checks pending until actual output is supplied.

## Ownership
Own compose.yaml, compose.full-dev.yaml, scripts/**, infra/**, tests/run-tests.ps1, tests/results/README.md, docs/FULL_DEVELOPMENT.md and AGENTS/AGENT-06.md. A2 provider/model code, A3 API/run code, A4 frontend, A5 Knowledge, A1 architecture/status. Coordinate shared environment/API contracts.

## Acceptance
- Existing full-dev mock startup still works.
- Explicit local mode starts only selected engine and refuses absent/invalid model artifacts.
- Startup never downloads model weights.
- API uses correct private inference service and reports real model identity/loaded state.
- Health/profile dependencies are coherent; no false-ready status.
- PowerShell runner continues after failures and returns correct exit status.
- Security review has evidence; skipped checks are explicit.

## Git/evidence
Main only; no branches/worktrees/PRs/force-push/reset/clean. Owner authorized direct commits to main. Preserve unrelated changes and volumes. Never use destructive cleanup. Never commit .env, passwords, tokens, model files, raw logs or user data.

## Final report
Changed files/SHAs; Compose commands/env variables; tests/output/exit codes; service health/ports/network evidence; skipped owner-only checks; A2/A3/A1 handoffs.

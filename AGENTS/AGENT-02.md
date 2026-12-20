# Agent 02 — Self-Hosted Model Infrastructure

**Role:** Local model serving, registry, profiles and hardware-aware inference  
**Current cycle:** CYCLE-02 — Final integration and acceptance  
**Status:** IMPLEMENTED_UNVERIFIED

## CYCLE-02 delivery

- Existing local provider hardening retained: bounded concurrency, connect/read/overall deadlines, strict incremental SSE parsing, typed protocol/timeout/unavailable errors and cancellation-safe semaphore release.
- Explicit `INFERENCE_MODE=mock|local` is integrated into settings and provider factory. The mock is deterministic and visibly marked **DEMO MOCK — NOT AN AI MODEL**.
- Local inference URL validation accepts loopback, RFC-private/link-local addresses and the known Compose inference service names only. Public hosted endpoints are rejected; there is no hosted provider selection or fallback.
- `/api/models/active` and `/api/models/ready` report mode and readiness independently from database health.
- Added deterministic configuration/provider-selection and public-endpoint rejection tests under root `tests/model/`.
- Existing provider transport tests and operator manifest are retained; no GGUF candidate is approved.

## Verification record

- Status: IMPLEMENTED_UNVERIFIED.
- Source inspected on GitHub `main`; no local checkout or executable Python/PowerShell/Docker environment was attached.
- Commands not executed: `$env:PYTHONPATH='backend'; python -m pytest tests/model -q`; `ruff check backend/app`; `docker compose config`; Docker Desktop startup; real GGUF load.
- Exit codes: NOT RUN. No test/build is marked TESTED_PASS.
- No local hardware was inspected. No model candidate is recommended or marked compatible.

## Files changed by this final A2 integration commit

- `backend/app/config.py`
- `tests/model/test_mode_config.py`
- `tests/model/README.md`
- `AGENTS/AGENT-02.md`

Earlier A2 commits also introduced `backend/app/providers/mock.py`, updated `backend/app/providers/registry.py`, `backend/app/routers/models.py`, and updated `.env.example`.

## Cross-agent dependencies and blockers

- A6 owns Compose and test harness. The current Compose API service sets the local `LLM_BASE_URL` but does not override `INFERENCE_MODE` or `INFERENCE_BACKEND`; the supplied `.env.example` therefore selects mock by default. But the canonical `tests/run-tests.ps1` is still absent from the source tree and A6's task ledger remains IN_PROGRESS. CPU profile model-file preflight and Compose readiness remain A6 work.
- `/health/ready` is DB readiness only. A2 model readiness is available separately at `/api/models/ready`.
- A3 owns chat route/lifecycle. The legacy conversation route still converts provider failures to a generic SSE error and full client-disconnect cancellation is not verified; adapter cancellation tests do not prove route-level cancellation.
- Existing legacy `backend/tests/` files were not moved because A5/A6 ownership and import migration require coordination.
- No verified GGUF license, immutable revision, SHA-256 or compatibility record exists. Do not select or download a model without owner hardware and provenance evidence.

## Acceptance

- [x] Deterministic demo mock and real local mode explicitly separated.
- [x] Mock visibly labelled as not an AI model.
- [x] Public hosted inference endpoints rejected by settings validation.
- [x] Local provider deadlines, bounded concurrency and typed streaming errors exist.
- [x] New model tests live under root `tests/`.
- [x] Model manifest template exists and contains verification fields.
- [ ] Docker Desktop default startup verified without weights or paid credentials.
- [ ] A6 Compose validation and fail-fast GGUF checks verified.
- [ ] All model/provider tests and Ruff executed successfully.
- [ ] Real local GGUF load and host resource measurement recorded.

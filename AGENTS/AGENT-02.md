# Agent 02 — Self-Hosted Model Infrastructure

**Role:** Local model serving, registry, profiles and hardware-aware inference  
**Current cycle:** CYCLE-03 — Model health, identity and failure visibility  
**Status:** IMPLEMENTED_UNVERIFIED

## CYCLE-02 delivery

- Existing local provider hardening retained: bounded concurrency, connect/read/overall deadlines, strict incremental SSE parsing, typed protocol/timeout/unavailable errors and cancellation-safe semaphore release.
- Explicit `INFERENCE_MODE=mock|local` is integrated into settings and provider factory. The mock is deterministic and visibly marked **DEMO MOCK — NOT AN AI MODEL**.
- Local inference URL validation accepts loopback, RFC-private/link-local addresses and the known Compose inference service names only. Public hosted endpoints are rejected; there is no hosted provider selection or fallback.
- `/api/models/active` and `/api/models/ready` report mode and readiness independently from database health.
- Added deterministic configuration/provider-selection and public-endpoint rejection tests under root `tests/model/`.
- Existing provider transport tests and operator manifest are retained; no GGUF candidate is approved.

## CYCLE-03 delivery

- Added a typed, sanitized provider health contract that separately reports provider availability, inference service availability, configured model, actual model identity and loaded state.
- Local health probes the runtime model catalog and only marks the configured model loaded when its exact configured identifier is present. A reachable server with an absent/mismatched model is not ready.
- Mock mode remains explicitly available as a deterministic demo but reports `inference_service_available=false`, `model_loaded=false`, `ready=false` and `demo=true`; it cannot masquerade as an AI model.
- Expanded `/api/models/active` and `/api/models/ready` with the normalized status contract. Removed the internal inference base URL from the public model status response.
- Added normalized bounded error codes for unavailable, timeout, authentication, endpoint, upstream, rate-limit, protocol and configured-model-not-loaded states. Provider exceptions expose a stable `as_dict()` shape.
- Added inference Prometheus counters and histograms for request outcomes, end-to-end duration and time-to-first-token. Labels are limited to mode, backend, finite outcome and finite error code.
- Added health/failure tests using `httpx.MockTransport`; tests do not require a live model, hosted provider or model download.
- Follow-up hardening: compare the configured model against the complete runtime catalog before limiting the UI preview to 32 entries; canonicalize backend metric labels into a finite allowlist to prevent label-cardinality drift. Added regression tests for both cases.

## Verification record

- Status: IMPLEMENTED_UNVERIFIED.
- Source inspected and changes committed through GitHub source APIs. No local checkout or executable Python/PowerShell/Docker environment was attached.
- Commands not executed: `$env:PYTHONPATH='backend'; python -m pytest tests/model -q`; `ruff check backend/app tests/model`; Docker Compose startup; real local model load.
- Exit codes: NOT RUN. No test/build is marked TESTED_PASS.
- No local hardware was inspected. No model candidate is recommended or marked compatible.

## Files changed in CYCLE-03

- `backend/app/providers/base.py`
- `backend/app/providers/mock.py`
- `backend/app/providers/openai_compatible.py`
- `backend/app/providers/metrics.py`
- `backend/app/routers/models.py`
- `tests/model/test_health_status.py`
- `tests/model/README.md`
- Follow-up commits: `015e4a1f3250f71ae313a96d31b906fed1660e42`, `ca6fc5c3b31832778e9e9be4b39bcb82d1482470`, `6136729b3b02aeaf50ef0bf967a7e8b1b883cffe`, `aa50e1ba3c9527d09933cbea6455aa0f89c1a72f`
- `AGENTS/AGENT-02.md`

## Remaining limitations

- The status probe relies on the OpenAI-compatible `GET /models` catalog. A runtime that does not implement this endpoint needs an explicit adapter; it is not guessed or treated as ready.
- The legacy conversation SSE route still emits its generic error envelope; its route/lifecycle integration is outside this agent's owned files. Provider exceptions now carry stable error codes for the route integration.
- The real local model load and host resource measurement remain unverified. No model is downloaded or selected without owner hardware and provenance information.
- Docker Desktop default startup and the complete CYCLE-03 acceptance suite remain unverified by this agent.

## Acceptance

- [x] Deterministic demo mock and real local mode explicitly separated.
- [x] Mock visibly labelled as not an AI model and never reported as a loaded model.
- [x] Public hosted inference endpoints rejected by settings validation.
- [x] Local provider deadlines, bounded concurrency and typed streaming errors retained.
- [x] Model status distinguishes service reachability from configured model loaded state and actual model identity.
- [x] Status responses use sanitized normalized error codes and do not expose the inference URL.
- [x] Inference request, duration and time-to-first-token metrics added with bounded labels.
- [x] New health/failure tests live under root `tests/`.
- [ ] All model/provider tests and Ruff executed successfully.
- [ ] Docker Desktop default startup verified without weights or paid credentials.
- [ ] Real local GGUF load and host resource measurement recorded.

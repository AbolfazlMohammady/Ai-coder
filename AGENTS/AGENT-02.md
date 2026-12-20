# Agent 02 — Self-Hosted Model Infrastructure

**Role:** Local model serving, registry, profiles and hardware-aware inference  
**Current cycle:** CYCLE-02 — Lightweight Local Inference That Actually Starts  
**Status:** IMPLEMENTED_UNVERIFIED

## CYCLE-02 execution record (2026-12-20)

### Implemented in source
- Existing local provider hardening retained: bounded concurrency, connect/read/overall deadlines, incremental SSE validation, typed protocol/timeout/unavailable errors and cancellation-safe semaphore release.
- Added explicit `INFERENCE_MODE=mock|local`; default mode is a deterministic demo, visibly labelled as **not an AI model**.
- Added registry selection for demo mock versus configured local runtime. Removed provider-factory caching so a stale cached mock/local instance cannot leak across test/configuration boundaries. Hosted inference is not selected as a backend.
- Model endpoints report mode/readiness and distinguish demo from self-hosted inference.
- Added config/mock selection and provider registry tests under `tests/model/`.
- Existing A2 provider suite and operator manifest under `tests/model/` and `tests/models/` were preserved.

### Verification
- Status: IMPLEMENTED_UNVERIFIED. This environment has GitHub source access only; no local checkout, Python runtime, PowerShell or Docker Engine was available.
- Not run: `cd backend; python -m pytest ../tests/model -q`; Ruff; Compose validation/build; Docker Desktop smoke; GGUF load; performance benchmark.
- No local hardware measurements or verified model revision/license/hash evidence is available. No GGUF candidate is recommended.

### Files changed by this cycle
- `backend/app/config.py`
- `backend/app/providers/mock.py` (new)
- `backend/app/providers/registry.py`
- `backend/app/routers/models.py`
- `.env.example`
- `tests/model/test_mode_config.py` (new/updated)
- `tests/model/test_registry.py` (new)

### Remaining / integration dependencies
- A6 owns Compose and test harness. As inspected at HEAD `c4f8301`, `compose.yaml` still does not explicitly pass `INFERENCE_MODE` or `INFERENCE_BACKEND` to the API service. A6 must wire those values so the `.env.example` mock default is effective in Docker.
- A6 must keep CPU llama.cpp opt-in, validate GGUF path/readability before container startup, confirm the image command and health endpoint against a pinned image digest, and add the canonical PowerShell test runner. The current Compose llama.cpp image and GPU engine examples use mutable tags.
- A3 owns API run lifecycle. Provider stream cancellation releases its semaphore, but end-to-end HTTP disconnect cancellation and the interaction with durable runs require A3-owned integration tests.
- The GitHub-only environment cannot inspect a local working tree or run Python, Ruff, PowerShell, Docker, Alembic, npm or browser tests. No runtime test has been marked passed.
- A3 owns run lifecycle; disconnect/cancellation semantics need API integration tests with the provider's cancellation-safe semaphore.
- Existing legacy `backend/tests/` files remain untouched because relocating A5/A6 tests is outside A2 ownership.
- The mock default is correctly represented in backend configuration and `.env.example`, but Docker startup remains unverified until A6 wires mode/backend explicitly in Compose.

## Acceptance checklist
- [x] Mock vs local configuration represented explicitly.
- [x] Mock is deterministic and unmistakably labelled as not an AI model.
- [x] Local provider has bounded concurrency, typed errors and timeout limits.
- [x] No provider-level hosted fallback.
- [x] All new tests live under root `tests/`.
- [x] Manifest template exists; model approval is gated on evidence.
- [ ] Default Docker Desktop startup verified without model weights.
- [ ] CPU llama.cpp startup and missing-model diagnostics verified.
- [ ] Python tests/Ruff and Docker smoke tests executed.
- [ ] Real local GGUF load and host resource measurement recorded.

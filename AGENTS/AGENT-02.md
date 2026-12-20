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
- `tests/model/test_mode_config.py` (new/updated)\n- `tests/model/test_registry.py` (new)

### Remaining / integration dependencies
- A6 owns Compose and test harness. Compose currently injects an LLM URL and starts API with DB/web in the default service graph; align environment injection with `INFERENCE_MODE=mock` and provide an explicit CPU runtime profile plus fail-fast GGUF path/readability validation.
- A6 should check llama.cpp image command and health endpoint against a pinned image digest.
- A3 owns run lifecycle; disconnect/cancellation semantics need API integration tests with the provider's cancellation-safe semaphore.
- Existing legacy `backend/tests/` files remain untouched because relocating A5/A6 tests is outside A2 ownership.
- The mock default is only safe when Compose preserves its mode/backend values; compose.yaml has not been changed in this A2-only pass.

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

# Agent 02 — Self-Hosted Model Infrastructure

**Role:** Local model serving, registry, profiles and hardware-aware inference  
**Current cycle:** CYCLE-04 — Real local inference and provider contract  
**Status:** IMPLEMENTED_UNVERIFIED

## CYCLE-02 delivery

- Explicit `INFERENCE_MODE=mock|local` is integrated into settings and provider factory. The mock is deterministic and visibly marked **DEMO MOCK — NOT AN AI MODEL**.
- Local inference URL validation accepts loopback, RFC-private/link-local addresses and the known Compose inference service names only. Public hosted endpoints are rejected; there is no hosted provider selection or fallback.
- Local provider has bounded concurrency, connect/read/overall deadlines, strict incremental SSE parsing and typed protocol/timeout/unavailable errors.
- Deterministic configuration/provider-selection and public-endpoint rejection tests live under root `tests/model/`.

## CYCLE-03 delivery

- Added a typed, sanitized provider health contract that separately reports provider availability, inference service availability, configured model, actual model identity and loaded state.
- Mock mode reports no inference service, no loaded model and `ready=false`; it cannot masquerade as an AI model.
- Added `/api/models/active` and `/api/models/ready` model status APIs without exposing the internal inference URL.
- Added normalized bounded error codes and provider Prometheus metrics for request outcomes, duration and time-to-first-token with bounded labels.
- Compared configured model against the complete runtime catalog before limiting the UI preview and canonicalized backend metric labels into a finite allowlist.

## CYCLE-04 delivery

- Expanded the provider contract with typed `ProviderCapabilities` and `GenerationVerification`. Generation verification is an explicit per-request result, not a persistent health field; the current adapter truthfully advertises text streaming and cooperative async-stream cancellation only; tool calls, vision, embeddings and reasoning-effort negotiation remain unsupported.
- Split process reachability, service health, runtime catalog membership and verified loaded state using `inference_service_available`, `inference_service_healthy`, `model_catalog_match`, `model_load_state` (`loaded|not_loaded|unknown`) and `model_loaded`. A generic OpenAI-compatible catalog match is no longer treated as proof that the model is loaded.
- Added backend-specific load evidence: llama.cpp, vLLM and SGLang require exact catalog identity plus HTTP 200 from `/health`; Ollama uses its native `/api/ps` loaded-model list. Unsupported/insufficient evidence remains `unknown`, not ready.
- Added explicit `POST /api/models/generation-check`. It performs one short bounded local generation only when requested, discards generated text, and returns model identity, elapsed time and a normalized result. It never runs during startup or ordinary health polling.
- Tightened `LLM_BASE_URL` validation to reject embedded credentials, query parameters and fragments. Bounded `LLM_MODEL` as a runtime identifier (not a filesystem path/artifact filename), sanitized catalog IDs and removed model catalogs from public status responses; kept `LLM_API_KEY` single-line and bounded.
- Replaced per-instance concurrency semaphores with a per-event-loop, per-runtime shared limiter so the registry's request-scoped provider instances obey one process-local concurrency bound. The overall deadline covers semaphore admission and stream consumption; queue saturation returns `inference_overloaded`, and cancellation/stream close releases the slot.
- Added deterministic tests for backend-specific loaded-state evidence, Ollama status, explicit generation verification, SSE model-identity mismatch, missing model behavior, URL/model validation, bounded queue admission and cross-instance concurrency.
- Expanded the operator manifest template with source URL, immutable revision, exact artifact hash, verified license/attribution, GGUF metadata, runtime version, capability evidence, separate RAM/VRAM estimates versus measured values, and explicit verification flags. No model candidate is preselected.
- Corrected health semantics: adapter selection, process reachability and inference-service health are separate facts. HTTP error responses prove the process responded, while network failure/timeout reports it unreachable. The legacy `health()` boolean reflects reachability; the public `healthy` flag reflects a successful service health contract.
- Added a normalized `inference_upstream_disconnected` failure for premature upstream transport disconnects, with tests asserting safe public diagnostics.
- Added explicit local provider-factory selection and health-semantics regression coverage under `tests/model/`.
- Updated model serving/deployment/operator docs with exact status semantics and manual verification commands.

## Verification record

- Status: IMPLEMENTED_UNVERIFIED.
- Source inspected and changes authored through GitHub source APIs. No local checkout or executable Python/PowerShell/Docker environment is attached.
- Commands not executed: `$env:PYTHONPATH='backend'; python -m pytest tests/model -q`; `ruff check backend/app tests/model`; Docker Compose startup; real local model load; `POST /api/models/generation-check` against an operator-supplied artifact.
- Exit codes: NOT RUN. No test/build is marked TESTED_PASS.
- No local hardware was inspected. No model candidate is recommended or marked compatible.

## Files changed in CYCLE-04

- `backend/app/providers/base.py`
- `backend/app/providers/mock.py`
- `backend/app/providers/openai_compatible.py`
- `backend/app/config.py`
- `backend/app/routers/models.py`
- `tests/model/test_health_status.py`
- `tests/model/test_provider.py`
- `tests/model/test_mode_config.py`
- `tests/model/README.md`
- `docs/MODEL_SERVING.md`
- `docs/MODEL_DEPLOYMENT.md`
- `tests/models/manifest.example.yaml`
- `AGENTS/AGENT-02.md`

## Remaining limitations

- The adapter only supports text streaming. Tool-call, vision, embedding and reasoning capabilities require dedicated typed adapters and conformance tests.
- The explicit generation-check API is a local-development operator probe. It does not persist verification history and should not be exposed publicly without authentication/rate limiting.
- Generic OpenAI-compatible backends cannot prove loaded state through the catalog alone; they remain `unknown` until a backend-specific probe is implemented.
- CPU `MODEL_FILE` existence/readability/GGUF-format and context-limit preflight belongs to A6's Compose/startup ownership; the current Compose profile still uses a placeholder model filename and has not been run here.
- Current vLLM/SGLang Compose services pass Hugging Face model IDs directly to runtimes and can download weights on an empty cache. A6 must require an operator-prepared artifact/cache or a separate explicit import/download action before those profiles are used.
- A3 should map `inference_upstream_disconnected` to a bounded public SSE code/message or intentionally collapse it to `inference_unavailable`; A2 owns the typed transport error only.
- Real local model loading, owner hardware measurement, Windows/Docker Compose integration and actual generation remain unverified. No weights are downloaded or selected without operator-supplied artifact and provenance information.
- A3 owns conversation route error-event integration and chat streaming lifecycle. A6 owns Compose runtime wiring and the Windows QA harness.

## Acceptance

- [x] Mock remains explicit and labelled DEMO MOCK — NOT AN AI MODEL.
- [x] Local mode selects only a private/local runtime; public hosted URLs are rejected.
- [x] Provider exposes typed text streaming, normalized errors, capability metadata and cancellation behavior.
- [x] Runtime reachability, exact model catalog match, loaded state and generation verification are distinct.
- [x] Ollama loaded state is checked through its native process endpoint.
- [x] Missing/unreachable/mismatched model and unsupported loaded-state evidence do not report ready.
- [x] Overall deadline bounds both concurrency admission and stream execution.
- [x] Explicit generation smoke-test endpoint returns no model-generated content.
- [x] Deterministic tests added under root `tests/model/`.
- [x] Operator manifest template contains provenance, license, artifact, runtime, capability and unmeasured-resource fields without recommending an unverified model.
- [ ] CPU model-file/context preflight implemented and verified by A6.
- [ ] All model/provider tests and Ruff executed successfully.
- [ ] Docker Desktop local inference profile verified with an operator-supplied artifact.
- [ ] Real local generation verified and recorded on owner hardware.

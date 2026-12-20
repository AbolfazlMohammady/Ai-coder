# Agent 02 — Self-Hosted Model Infrastructure

**Role:** Local model serving, registry, profiles and hardware-aware inference  
**Previous milestone:** Local inference adapter and engine profiles delivered (reported; configuration inspected).  
**Current cycle:** CYCLE-02 — Lightweight Local Inference That Actually Starts  
**Status:** IMPLEMENTED_UNVERIFIED

## Findings
- LLM_BASE_URL defaults to `http://llama-cpp:8080/v1`, not a hosted API.
- llama.cpp is in Compose profile `cpu`; it is not started by plain `docker compose up`.
- MODEL_FILE defaults to `replace-with-downloaded-model.gguf`; operator must provide the model.
- vLLM/SGLang profiles use remote model IDs and may download weights when enabled. They are optional heavy GPU profiles.
- Provider adapter currently streams text only and skips malformed chunks. It does not expose tool calls, multimodal parts or cancellation.
- No actual model load/benchmark evidence exists.

## CYCLE-02 execution record (2026-12-20)\n\nImplemented in source; execution remains unverified because this GitHub-only environment provides no repository checkout, PowerShell, Docker Engine or Python test runtime. The current commit is the evidence baseline; do not mark the cycle DONE until local/CI tests pass.\n\n### Completed in source\n- Added typed connect/read/overall timeout and bounded provider concurrency settings.\n- Added typed provider failure classes; health is true only for 2xx responses.\n- Made SSE parsing incremental and strict for malformed payloads and missing terminal sentinel.\n- Added isolated deterministic provider tests under tests/model using httpx.MockTransport.\n- Added a manifest template and an explicit manual model approval gate. No model was selected because exact license/provenance and pinned-engine compatibility were not verified.\n\n### Remaining / blocked\n- Execute pytest and Ruff locally/CI; verify exact exit codes.\n- A6 owns Compose and test harness: coordinate a safe CPU profile validation and check GGUF path/readability and pinned llama.cpp compatibility there.\n- A3 owns request lifecycle: API-level disconnect/cancellation propagation remains outside this adapter-only change.\n- No real llama.cpp/GGUF load or hardware memory measurement has been performed.\n\n### Files changed\n- backend/app/config.py\n- backend/app/providers/openai_compatible.py\n- backend/app/providers/registry.py\n- tests/model/test_provider.py\n- tests/model/README.md\n- tests/models/manifest.example.yaml\n\n### Tests\n- Not executed in this environment (no local checkout/Python runtime): IMPLEMENTED_UNVERIFIED.\n- Suggested command: `cd backend; python -m pytest ../tests/model -q`; `ruff check app`.\n\n## CYCLE-02 tasks
1. Make local development honest and easy: separate mock test mode from real llama.cpp mode; document exact commands for each. Never present mock as real LLM inference.
2. Ensure normal app development can start without downloading model weights. A lightweight deterministic mock inference service may be used only for tests/demo and must be visibly labelled.
3. Review Compose profiles and make CPU-only local model start explicit; validate health path and command compatibility with pinned llama.cpp image. Replace placeholder ambiguity with a clear startup validation/error if model file is missing.
4. Add a model manifest example containing model ID, exact revision/hash, license, artifact path, quantization, engine, context cap and expected memory. Do not select a heavy model before hardware is known.
5. Add bounded request concurrency/timeouts and graceful provider errors without silently retrying to hosted services.
6. Add adapter tests under `tests/model/`: health, stream chunks, malformed SSE, upstream unavailable, timeout and no-remote-fallback invariant.
7. Document one small GGUF candidate for CPU smoke testing only after verifying its current license and compatibility. Do not auto-download it in Docker startup.

## Acceptance criteria
- Clean Docker Desktop startup path does not require commercial LLM keys or model download.
- Mock mode is unmistakably not a real LLM.
- Real local inference works after owner supplies a compatible GGUF.
- Missing model/unsupported/GPU errors are explicit and actionable.
- No silent cloud fallback.

Main only. No branches/worktrees/PR/force push/destructive reset. Preserve unrelated work. All tests under `tests/model/`. Commit only if owner authorizes.
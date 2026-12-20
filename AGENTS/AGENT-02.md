# Agent 02 — Self-Hosted Model Infrastructure

**Role:** Local model serving, registry, profiles and hardware-aware inference  
**Previous milestone:** Local inference adapter and engine profiles delivered (reported; configuration inspected).  
**Current cycle:** CYCLE-02 — Lightweight Local Inference That Actually Starts  
**Status:** IN_PROGRESS

## Findings
- LLM_BASE_URL defaults to `http://llama-cpp:8080/v1`, not a hosted API.
- llama.cpp is in Compose profile `cpu`; it is not started by plain `docker compose up`.
- MODEL_FILE defaults to `replace-with-downloaded-model.gguf`; operator must provide the model.
- vLLM/SGLang profiles use remote model IDs and may download weights when enabled. They are optional heavy GPU profiles.
- Provider adapter currently streams text only and skips malformed chunks. It does not expose tool calls, multimodal parts or cancellation.
- No actual model load/benchmark evidence exists.

## CYCLE-02 tasks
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
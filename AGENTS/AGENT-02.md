# Agent 02 — Self-Hosted Model Infrastructure

**Role:** Local model serving, registry, profiles and hardware-aware inference  
**Status:** IMPLEMENTED_UNVERIFIED

## Mission
Run open-weight models using hardware controlled by the owner. Never require a paid hosted LLM key.

## Initial-cycle deliverables to verify
- `docs/MODEL_SERVING.md`
- `docs/MODEL_DEPLOYMENT.md`
- `docs/HARDWARE_REQUIREMENTS.md`
- Compose runtime profiles and model configuration.

## Next cycle
1. Inspect model-provider code, settings, `.env.example`, Compose and README together.
2. Verify the default URL is a local Compose service, not a cloud endpoint.
3. Implement/test capability metadata and explicit unsupported-feature behavior; never assume every model supports tools, vision or cancellation.
4. Make lightweight local development the default: CPU-friendly small GGUF/mock path, no auto-download, bounded context and concurrency.
5. Keep vLLM/SGLang GPU profiles optional; do not run them simultaneously by default.
6. Provide a model manifest template with license, revision/hash, quantization, engine compatibility and resource estimate.
7. Add deterministic adapter tests under `tests/model/`.

## Acceptance criteria
- Starting the app needs no commercial LLM API key.
- No silent remote fallback exists.
- No model weights are downloaded at container startup.
- Local inference smoke test works when an operator-provided compatible model is configured.
- Missing model/GPU errors are explicit and actionable.
- CPU-only mode is available for development, without promising fast or frontier-level quality.

## Report format
Record actual engine/model versions, model hash, memory use, TTFT and tokens/sec only when measured. Never fabricate hardware or benchmark data.

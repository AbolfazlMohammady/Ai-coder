# Model serving architecture

## Scope

AI-Coder owns model-serving configuration and calls a private inference endpoint. It does not require OpenAI, Anthropic, Gemini, OpenRouter, or another hosted model API. The API process does not download weights. Runtime profiles must use operator-supplied artifacts or an explicit import/download action; the current vLLM and SGLang Compose profiles still need A6 changes before they meet this requirement.

## Architecture

React UI -> FastAPI gateway -> provider adapter -> private Compose inference network -> selected runtime.

The `/v1` path is an OpenAI-compatible wire protocol only; the default URL points to a local Compose service, not OpenAI's cloud service.

## Provider contract

- `ChatProvider.stream()` yields incremental text deltas from the selected local runtime.
- `ProviderError.as_dict()` exposes stable `code` and safe `message` fields. The adapter does not expose upstream credentials, raw exception strings, or its configured base URL.
- `ProviderCapabilities` reports only adapter behavior that is actually implemented. Current local adapter supports text streaming and cooperative cancellation by closing/cancelling the async stream. Tool calls, vision, embeddings and reasoning-effort negotiation are explicitly false.
- The provider uses a per-event-loop, per-runtime shared concurrency limiter across request-scoped provider instances, connect/read/overall deadlines and an overall deadline that includes time waiting for a concurrency slot. Queue saturation returns `inference_overloaded`.
- Cancellation propagates through the async generator and closes the HTTP streaming context; the semaphore slot is released.

## Model status is not one boolean

`GET /api/models/active` and `GET /api/models/ready` expose separate evidence:

| Field | Meaning |
|---|---|
| `provider_available` | The configured local adapter is valid and selected in this process; this remains true when its runtime is offline. |
| `inference_service_available` | The runtime process responded to the HTTP probe. Network failure or timeout is false; HTTP errors still prove reachability. |
| `inference_service_healthy` | The required runtime status/catalog contract responded successfully. A reachable 404/5xx is available but not healthy. |
| `model_catalog_match` | Exact `LLM_MODEL` identifier appears in the runtime catalog. |
| `model_load_state` | `loaded`, `not_loaded` or `unknown`, based on backend-specific evidence. |
| `model_loaded` | The runtime provides sufficient evidence that the configured model is loaded. |
| `ready` | Local mode, reachable and healthy service, exact catalog match and confirmed loaded state. |

Backend evidence:
- llama.cpp, vLLM and SGLang: exact model ID in `/v1/models` must match and the runtime's `/health` endpoint must return HTTP 200. A catalog match without a healthy engine is not ready.
- Ollama: `/v1/models` proves installation/catalog membership only; a valid `/api/ps` response proves service health and its loaded-model list confirms whether the configured model is currently loaded.
- Generic OpenAI-compatible backends: catalog membership alone is not treated as proof of loaded state. The state remains `unknown` until a backend-specific adapter can verify it.

A successful health/catalog check is not proof of generation. In a trusted local development environment, an operator can explicitly call `POST /api/models/generation-check`. This runs one short bounded local generation, discards the generated text, and returns only verification status, model identity, elapsed time and a normalized error. It never runs during application startup or ordinary status polling; the route returns 404 outside `development`, `local` or `test` environments.

## Modes and capabilities

- `INFERENCE_MODE=mock` with `INFERENCE_BACKEND=mock`: deterministic demo only. Responses are labelled **DEMO MOCK — NOT AN AI MODEL**. It reports no inference service, no catalog match, no loaded model and no generation verification.
- `INFERENCE_MODE=local`: uses only the configured private/local endpoint. Public hosted endpoints are rejected by settings validation. There is no hosted or mock fallback.
- `LLM_MODEL` is a runtime model identifier, not an artifact filename or filesystem path. It is trimmed, non-empty, limited to 256 characters and rejects control characters/path segments.
- Runtime model IDs are sanitized before use; model catalog lists and filesystem paths are not returned by the public status endpoints.
- `LLM_BASE_URL` must be an absolute private/local HTTP(S) URL and cannot contain embedded credentials, query parameters or fragments.

## Model profiles and capability truth

A future persistent registry may store model ID, source URI, exact revision/digest, model architecture, model license and URL, gated access, quantization, tokenizer/chat template, context/output limits, modalities, tool-call format, reasoning parameter mapping, embeddings/reranking roles, runtime compatibility, resource estimates and operator verification state.

Profiles are routing presets, not proof of capability. Capabilities must be evaluated per model + runtime + version, ideally with explicit conformance probes. Never send a generic reasoning-effort field to an engine without a model-specific mapping.

## Security boundaries

Runtime ports are not published to the host. The Compose inference network is internal; the API is the only service attached to both app and inference networks. Do not mount Docker socket, host home or arbitrary workspace paths into the inference container. Keep Hub tokens out of image build args, command arguments and logs; use secret injection for gated weights. Runtime API keys do not replace network isolation and application authorization.

The default mock path and llama.cpp path use operator-supplied artifacts; llama.cpp mounts a host model directory read-only. **The current vLLM and SGLang Compose profiles pass remote Hugging Face model IDs and may download weights when their containers start if the cache is empty. Do not launch those profiles until A6 makes the artifact/cache operator-supplied or adds a separate explicit import/download action.** Pin exact image tags/digests for production.

## Operational notes

Use one runtime profile per GPU unless resources are explicitly split. Dynamic loading, unloading, model routing and persistent model profiles are not implemented by this gateway. Do not claim tool calling, vision, embeddings or structured output until a typed adapter and conformance tests exist.

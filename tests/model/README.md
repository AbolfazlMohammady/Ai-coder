# Model inference tests and operator manifest

Run the model tests from repository root in PowerShell:

```powershell
$env:PYTHONPATH = "backend"
python -m pytest tests/model -q
```

All test fixtures use deterministic providers or `httpx.MockTransport`; they do not call a hosted provider or download model weights.

## Inference modes

- `INFERENCE_MODE=mock` with `INFERENCE_BACKEND=mock`: deterministic demo only. Responses are labelled **DEMO MOCK — NOT AN AI MODEL**. The status API reports the demo provider as available, but explicitly reports no inference service, no model catalog match and no loaded model.
- `INFERENCE_MODE=local`: uses only the configured private/local OpenAI-compatible endpoint. Public hosted endpoints and URL-embedded credentials/query metadata are rejected by settings validation.
- `GET /api/models/active` and `GET /api/models/ready` distinguish provider selection, inference service reachability, inference service health, exact model catalog match, backend-specific loaded-state evidence, actual model identity and adapter capabilities.
- `POST /api/models/generation-check` explicitly runs one short real generation, discards its output and returns only verification status, model ID, elapsed time and a normalized error. It is not part of startup or periodic health polling and its result is not persisted in the health snapshot.
- llama.cpp, vLLM and SGLang require an exact model-catalog match plus HTTP 200 from `/health`. Ollama checks `/api/ps`; generic OpenAI-compatible runtimes remain `unknown` unless an adapter can verify load state.
- Capability metadata currently advertises only text streaming and cooperative cancellation. Tool calls, vision, embeddings and reasoning-effort negotiation remain unsupported by this adapter.
- Model IDs are runtime identifiers, never filesystem paths or model artifact filenames. Model catalog lists are not returned by the public status endpoints.
- Status failures use bounded error codes such as `inference_unavailable`, `inference_auth_failed`, `inference_timeout`, `inference_overloaded`, `inference_protocol_error`, `inference_upstream_disconnected` and `configured_model_not_loaded`. Responses do not expose the internal inference URL or transport exception details.
- Concurrency limits are shared across request-scoped provider instances on the same API event loop. Tests cover this cross-instance bound and queue admission timeout.
- Inference metrics use bounded-cardinality labels; they never include model IDs, URLs, prompts or user identifiers.

For real local inference, copy `.env.example` to `.env`, set `INFERENCE_MODE=local`, select one supported local backend, provide the exact model ID and manually supply the model artifact before starting its opt-in runtime profile. Startup never downloads weights.

The manifest template in `tests/models/manifest.example.yaml` is an operator declaration, not an approved model profile. Fill it only after verifying immutable source revision, SHA-256, license/attribution, GGUF architecture, quantization and runtime version. RAM/VRAM fields remain estimates until measured on the owner's hardware.

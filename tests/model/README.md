# Model inference tests and operator manifest

Run the model tests from repository root in PowerShell:

```powershell
$env:PYTHONPATH = "backend"
python -m pytest tests/model -q
```

All test fixtures use deterministic providers or `httpx.MockTransport`; they do not call a hosted provider or download model weights.

## Inference modes

- `INFERENCE_MODE=mock` with `INFERENCE_BACKEND=mock`: deterministic demo only. Responses are labelled **DEMO MOCK — NOT AN AI MODEL**. The status API reports the demo provider as available, but explicitly reports no inference service and no loaded model.
- `INFERENCE_MODE=local` with a local backend such as `llama.cpp`: uses only the configured private/local OpenAI-compatible endpoint. Public hosted endpoints are rejected by settings validation.
- `GET /api/models/active` and `GET /api/models/ready` distinguish provider availability, inference service availability, configured model identity, actual model identity and whether the configured model appears in the runtime model catalog. A reachable server with a missing configured model is not ready.
- Status failures use bounded error codes such as `inference_unavailable`, `inference_auth_failed`, `inference_timeout`, `inference_protocol_error` and `configured_model_not_loaded`. Responses do not expose the internal inference URL or transport exception details.
- The API exposes bounded-cardinality inference metrics: request count/outcome, duration and time to first token. Labels contain only mode, configured backend, finite outcome and finite error code; never model IDs, URLs, prompts or user identifiers.

For real local inference, copy `.env.example` to `.env`, change the two mode variables to local, provide the exact model name and a GGUF file manually under `models/gguf/`, then start the CPU Compose profile after the A6 startup validation is integrated. Startup never downloads weights.

The manifest template in `tests/models/manifest.example.yaml` is an operator declaration, not an approved model profile. Fill it only after verifying immutable source revision, SHA-256, license/attribution, GGUF architecture, quantization and runtime version. RAM/VRAM fields remain estimates until measured on the owner's hardware.

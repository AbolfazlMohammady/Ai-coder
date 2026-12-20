# Model deployment

## Runtime selection

Run one inference runtime profile at a time unless hardware resources are deliberately partitioned.

### CPU/local: llama.cpp (default)

1. Copy `.env.example` to `.env`.
2. Download a compatible GGUF model yourself into `./models/gguf/`.
3. Set `MODEL_FILE` in `.env` to the exact filename.
4. Start:

```bash
docker compose --profile cpu up --build -d
docker compose ps
docker compose logs -f api llama-cpp
```

Weights are not downloaded by container startup. CPU mode uses `MODEL_GPU_LAYERS=0`; use non-zero offload only after checking GPU compatibility and available VRAM.

### NVIDIA: vLLM

Install a compatible NVIDIA driver and NVIDIA Container Toolkit. Verify `nvidia-smi` on the host and Docker GPU passthrough before launching. Set `INFERENCE_MODEL`, `MODEL_CONTEXT_SIZE`, `HF_HOME` and optional token secret for gated assets. Start:

```bash
docker compose --profile vllm up -d
docker compose logs -f vllm
```

The example image is configurable. For production, pin a tested release/digest. Do not expose port 8000 publicly; the service is private to the Compose inference network. The model may be fetched into the persistent cache on first launch, not on every restart.

### NVIDIA: SGLang

```bash
docker compose --profile sglang up -d
docker compose logs -f sglang
```

Select a release compatible with the host's CUDA driver, device and model. The sample profile is a starting point, not a validated production matrix. Pin a release before deployment.

### Development: Ollama

```bash
docker compose --profile ollama up -d
```

Ollama stores model state in a persistent volume. Pull models explicitly through its local CLI/API after the server is ready. Do not configure cloud endpoints for a self-hosted deployment.

## App endpoint configuration

Set `INFERENCE_BACKEND`, `LLM_BASE_URL` and `LLM_MODEL` to the selected runtime:
- llama.cpp: `http://llama-cpp:8080/v1`
- vLLM: `http://vllm:8000/v1`
- SGLang: `http://sglang:30000/v1`
- Ollama: `http://ollama:11434/v1`

The app gateway uses OpenAI-compatible chat-completions transport. The protocol name does not imply a dependency on OpenAI.

## GPU diagnostics

- Host: `nvidia-smi`
- Container passthrough (use an image matching installed driver support): `docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi`
- Runtime logs: `docker compose logs <service>`
- API-side runtime endpoint: `curl http://<service>:<port>/v1/models`

A successful host `nvidia-smi` does not prove Docker can expose the GPU. If GPU access fails, inspect NVIDIA Container Toolkit installation/runtime configuration and driver compatibility.

## Production hardening

Use private network ingress, proxy/TLS, authentication and authorization on the app, resource limits, backups, immutable image versions, health checks and monitored logs. Do not rely on an inference API key as the only security control. Add a dedicated authenticated model-control service before remote load/unload is implemented.

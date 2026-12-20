# Model deployment

## Runtime selection

Run one inference runtime profile at a time unless hardware resources are deliberately partitioned. The default development mode is deterministic mock and requires no model artifact. Switching to local inference is an explicit operator action.

### CPU/local: llama.cpp

1. Copy `.env.example` to `.env`.
2. Download a compatible GGUF model yourself into `./models/gguf/`.
3. Set `MODEL_FILE` to the exact filename and `LLM_MODEL` to the runtime model ID exposed by the server (not a file path or GGUF filename).
4. Set `INFERENCE_MODE=local` and `INFERENCE_BACKEND=llama.cpp`.
5. Start the opt-in CPU profile after A6's artifact preflight is present:

```powershell
docker compose --profile cpu up --build -d
docker compose ps
docker compose logs -f api llama-cpp
```

Weights are not downloaded by container startup. CPU mode uses `MODEL_GPU_LAYERS=0`; use non-zero offload only after checking GPU compatibility and available VRAM. The Compose CPU profile still uses a placeholder filename and does not yet have a verified artifact preflight. Do not start it until A6 implements fail-fast checks for file existence, readability, GGUF format and bounded context configuration.

### NVIDIA: vLLM

**Not ready for use as currently defined in Compose:** the current service passes a Hugging Face model ID directly to vLLM and mounts a cache. An empty cache can trigger a weight download when the container starts. Do not launch this profile until A6 changes it to require an operator-prepared local artifact/cache or a separate explicit import/download action. Install a compatible NVIDIA driver and NVIDIA Container Toolkit. Verify `nvidia-smi` on the host and Docker GPU passthrough before launching. Set `INFERENCE_BACKEND=vllm`, `LLM_BASE_URL=http://vllm:8000/v1`, `LLM_MODEL`, `MODEL_CONTEXT_SIZE`, `HF_HOME` and any gated-model secret through the approved secret mechanism. Start only after explicit operator configuration:

```powershell
docker compose --profile vllm up -d
docker compose logs -f vllm
```

The example image is configurable. For production, pin a tested release/digest. Do not expose port 8000 publicly. Do not assume a model cache is pre-populated or fetch weights as an application startup side effect.

### NVIDIA: SGLang

**Not ready for use as currently defined in Compose:** the current service passes a Hugging Face model ID directly to SGLang and mounts a cache. An empty cache can trigger a weight download when the container starts. Do not launch this profile until A6 changes it to require an operator-prepared local artifact/cache or a separate explicit import/download action. Set `INFERENCE_BACKEND=sglang`, `LLM_BASE_URL=http://sglang:30000/v1` and the exact model ID, then start only the SGLang profile:

```powershell
docker compose --profile sglang up -d
docker compose logs -f sglang
```

Select a release compatible with the host's CUDA driver, device and model. The sample profile is a starting point, not a validated production matrix. Pin a release before deployment.

### Development: Ollama

Set `INFERENCE_BACKEND=ollama` and `LLM_BASE_URL=http://ollama:11434/v1`, then start the Ollama profile:

```powershell
docker compose --profile ollama up -d
```

Ollama stores model state in a persistent volume. Pull models explicitly through its local CLI/API after the server is ready. `/v1/models` lists installed models; AI-Coder checks `/api/ps` separately to determine whether the configured model is currently loaded.

## Verify the actual model

The API's model status and generation check are separate:

```powershell
Invoke-RestMethod http://localhost:8080/api/models/active
Invoke-RestMethod http://localhost:8080/api/models/ready
Invoke-RestMethod -Method Post http://localhost:8080/api/models/generation-check
```

The generation check performs one short local inference request and discards its text output. It does not download weights and is available only in `development`, `local` and `test` environments. A successful `/models` response alone is not a successful generation test.

## App endpoint configuration

Set `INFERENCE_MODE=local`, `INFERENCE_BACKEND`, `LLM_BASE_URL` and `LLM_MODEL` to the selected runtime:
- llama.cpp: `http://llama-cpp:8080/v1`
- vLLM: `http://vllm:8000/v1`
- SGLang: `http://sglang:30000/v1`
- Ollama: `http://ollama:11434/v1`

The app gateway uses OpenAI-compatible chat-completions transport. The protocol name does not imply a dependency on OpenAI. Public hosted URLs, embedded URL credentials, query strings and fragments are rejected.

## GPU diagnostics

- Host: `nvidia-smi`
- Container passthrough (use an image matching installed driver support): `docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi`
- Runtime logs: `docker compose logs <service>`
- API-side runtime endpoint: `curl http://<service>:<port>/v1/models`

A successful host `nvidia-smi` does not prove Docker can expose the GPU. If GPU access fails, inspect NVIDIA Container Toolkit installation/runtime configuration and driver compatibility.

## Production hardening

Use private network ingress, proxy/TLS, authentication and authorization on the app, resource limits, backups, immutable image versions, health checks and monitored logs. Do not rely on an inference API key as the only security control. Add a dedicated authenticated model-control service before remote load/unload is implemented.

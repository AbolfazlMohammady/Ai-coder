# Model deployment

## Runtime selection

Use exactly one inference runtime profile at a time unless the host has separately budgeted devices/resources.

### CPU/local development (default)

```bash
cp .env.example .env
# Download a compatible GGUF file into ./models/gguf before starting.
docker compose --profile cpu up -d --build
```

Default server command mounts `./models/gguf` read-only and expects `MODEL_FILE` to name an existing GGUF file. No model is downloaded during container startup. Choose a small model suitable for the actual host; quality and performance depend strongly on model and quantization.

### NVIDIA GPU: vLLM

Install a supported NVIDIA driver and NVIDIA Container Toolkit, then verify `nvidia-smi` and Docker GPU visibility. Configure `INFERENCE_MODEL`, `HF_HOME` and optional Hugging Face access through a secret. Start:

```bash
docker compose --profile vllm up -d
docker compose logs -f vllm
```

vLLM uses the official `vllm/vllm-openai` image and exposes the compatible API only on the private Compose network. It requires a supported accelerator and model/runtime combination; CPU-only operation is not promised by this profile.

### NVIDIA GPU: SGLang

```bash
docker compose --profile sglang up -d
docker compose logs -f sglang
```

SGLang currently targets a compatible NVIDIA/CUDA deployment in this profile. Pin a tested release tag before production rollout; the example image tag is intentionally configurable.

### Developer: Ollama

Install or run Ollama locally. The `ollama` Compose profile starts the local server with a persistent model volume. Pull models explicitly after startup using the Ollama CLI/API. Do not select Ollama Cloud endpoints in a self-hosted deployment.

## Environment variables

See `.env.example`. Important settings:

- `INFERENCE_MODEL`: model ID/path passed to a runtime.
- `MODEL_FILE`: local GGUF filename under `./models/gguf`.
- `MODEL_CONTEXT_SIZE`: configured context length.
- `MODEL_GPU_LAYERS`: llama.cpp GPU offload layers; `0` means CPU.
- `VLLM_IMAGE`, `SGLANG_IMAGE`, `OLLAMA_IMAGE`: runtime image pins.
- `LLM_BASE_URL`, `LLM_MODEL`, `INFERENCE_BACKEND`: app-side gateway target and metadata.

Do not store actual access tokens in the checked-in env example.

## Health and troubleshooting

1. Check `docker compose ps` and `docker compose logs <runtime>`.
2. Check GPU visibility on host using `nvidia-smi`.
3. Check Docker GPU passthrough using `docker run --rm --gpus all nvidia/cuda:12.4.1-base-ubuntu22.04 nvidia-smi` with an image compatible with the host's supported driver.
4. Verify the runtime endpoint from the API container: `curl http://<service>:<port>/v1/models`.
5. Check model path/permissions and confirm the model file exists in the persistent mount.
6. For CUDA/driver failures, compare the selected runtime release requirements with installed driver and toolkit; do not blindly upgrade host drivers on a production machine.

## Production notes

- Use a private network for runtime services, a reverse proxy for public ingress, resource limits, persistent volumes, backups and immutable image tags.
- Add a dedicated authenticated model-control service before enabling remote model load/unload operations.
- The API currently performs inference requests directly; it is not yet a durable queue or multi-tenant scheduler.

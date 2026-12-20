# AI-Coder

A self-hostable AI workspace prototype: React + TypeScript frontend, FastAPI backend, PostgreSQL persistence, and a local-first model gateway.

> AI-Coder does not train a foundation model. It runs open-weight models through inference engines controlled by the operator. The default configuration targets a local llama.cpp server; no hosted LLM API key is required.

## Quick start (Docker)

Requirements: Docker Engine and the Compose plugin.

1. Copy the environment template:

```bash
# Windows PowerShell
Copy-Item .env.example .env

# macOS / Linux
cp .env.example .env
```

2. Download a compatible GGUF model yourself into `models/gguf/`. Set `MODEL_FILE` in `.env` to the exact filename. Model weights are not downloaded on container startup.

3. Start the CPU/local profile:

```bash
docker compose --profile cpu up --build -d
docker compose ps
docker compose logs -f api llama-cpp
```

Open **http://localhost:8080**.

Stop with `docker compose down`. To erase database/model-manager state intentionally, run `docker compose down -v`. Model files in `models/gguf` remain on the host.

## Select another local runtime

Configure `LLM_BASE_URL` and `LLM_MODEL` to match the selected runtime, then enable exactly one profile.

```bash
# NVIDIA GPU / vLLM
docker compose --profile vllm up -d

# NVIDIA GPU / SGLang
docker compose --profile sglang up -d

# Developer / Ollama
docker compose --profile ollama up -d
```

For GPU profiles, install a compatible host driver and NVIDIA Container Toolkit first. Review [Model deployment](docs/MODEL_DEPLOYMENT.md). Runtime services are private to the Compose inference network and are not published as public host ports.

## Configuration and architecture

- [Model serving architecture](docs/MODEL_SERVING.md)
- [Model deployment](docs/MODEL_DEPLOYMENT.md)
- [Hardware requirements](docs/HARDWARE_REQUIREMENTS.md)
- [Project context](docs/PROJECT_CONTEXT.md)

The protocol path named `/v1` is an OpenAI-compatible local API contract; the default URL is a Compose service, not OpenAI's cloud API.

## Current capabilities

- Chat-first responsive interface.
- Persistent conversations and messages in PostgreSQL.
- Streaming text generation through a self-hosted OpenAI-compatible model server.
- Default local llama.cpp Compose profile with persistent host model files.
- Optional vLLM, SGLang and Ollama runtime profiles.
- Liveness/readiness endpoints and active-runtime health endpoint.

## Not implemented yet

Authentication/workspaces, file and image uploads, MCP/plugin registry, skills marketplace, long-term memory, coding workspace/sandbox, browser automation, dynamic model routing/fallback, model load/unload control plane, queue/backpressure, cancellation propagation, resource monitoring, migrations and full production hardening remain future work.

Never expose this prototype publicly without adding authentication, secret management, rate limiting and sandbox isolation.

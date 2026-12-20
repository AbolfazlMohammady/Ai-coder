# Model serving architecture

## Scope

AI-Coder owns the model-serving configuration and calls a private inference endpoint. The app does not download weights on API startup and does not require OpenAI, Anthropic, Gemini, OpenRouter, or another hosted model API. The default profile is a portable llama.cpp server; operators can select another runtime profile.

## Architecture

```text
React UI
   |
FastAPI model gateway
   |  provider adapter (OpenAI-compatible wire protocol)
   |
private Docker network
   +-- llama.cpp (default portable profile)
   +-- vLLM (NVIDIA throughput profile)
   +-- SGLang (alternative NVIDIA profile)
   +-- Ollama (developer profile)
```

The OpenAI-compatible protocol is only an HTTP contract. It does not imply use of api.openai.com. The API container addresses the runtime by Compose service DNS and should not publish inference ports to the host in production.

## Provider boundary

- `ChatProvider` defines streaming and health-check behavior.
- `OpenAICompatibleProvider` implements the chat-completions streaming contract for compatible local servers.
- `GenerationOptions` validates common sampling parameters.
- `inference_backend` identifies the engine for observability/configuration; engine-specific capabilities must not be inferred from this label alone.

Current implementation scope: text chat streaming, basic sampling, and runtime health probing. The registry does not yet implement dynamic model discovery, load/unload, resource scheduling, queue admission, cancellation propagation, fallback, or persistent profiles. These are explicit follow-up milestones, not implemented features.

## Capability and model metadata

Treat capability data as model + runtime specific. Never assume every model has vision, tool calling, reasoning controls, embeddings, or reranking. Future registry records should track at least:

- model ID, source URI, revision/digest, architecture and parameter count when supplied by upstream metadata;
- model license and license URL, gated/access requirements, provenance;
- runtime and supported runtime versions;
- modalities, context and output limits, streaming and tool-call format;
- reasoning control mapping, embeddings/reranker role;
- quantization, weight format, tokenizer/chat template;
- memory requirements and operator-verified compatibility.

The Model Profile concept should separate general assistant, deep reasoning, software engineering, vision, embeddings, and reranking roles. A profile is a routing/configuration record, not a guarantee of model ability.

## Open-source reference review

Review date: 2026-12-20. Upstream documentation and licenses must be rechecked before a production version pin or redistribution.

| Project | Intended use in AI-Coder | License observed | Decision |
|---|---|---|---|
| vLLM | High-throughput GPU serving | Apache-2.0 | Optional GPU profile; verify the exact GPU, driver, CUDA and model combination. |
| SGLang | Alternative serving for agentic/high-throughput workloads | Apache-2.0 | Optional GPU profile; not enabled by default. |
| llama.cpp | Portable GGUF CPU/GPU inference | MIT | Default portable runtime profile. |
| Ollama | Simple local development model manager | MIT | Optional developer profile, not the production gateway. |
| OpenHands | Agent/workspace/event architecture reference | Check upstream before adopting individual components | Study architecture; do not import the full application into this subsystem. |
| LibreChat | Multi-provider chat UX and integration reference | MIT observed | Study UX patterns; no code copied. |
| Open WebUI | Local model management UX reference | Current license has branding restrictions for newer code; older versions have different licensing | Study behavior only; do not copy code. |
| AnythingLLM | Local LLM and RAG product reference | MIT observed on reviewed repository | Study configuration and workspace concepts; no code copied. |

Upstream references:
- https://docs.vllm.ai/en/latest/serving/openai_compatible_server/
- https://docs.vllm.ai/en/latest/deployment/docker/
- https://docs.sglang.ai/
- https://github.com/ggml-org/llama.cpp/tree/master/tools/server
- https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx
- https://github.com/All-Hands-AI/OpenHands
- https://github.com/LibreChat-AI/LibreChat
- https://github.com/open-webui/open-webui
- https://github.com/Mintplex-Labs/anything-llm

## Security

- Keep runtime services on an internal Compose network; do not expose ports publicly.
- Put authentication and TLS at the app/reverse-proxy boundary. A runtime API key alone may not secure all engine routes.
- Do not mount the Docker socket into the model server or API.
- Do not put Hub tokens in Compose command lines, logs, or committed env files. Use Docker secrets or a protected environment file if a gated model needs access.
- Mount model weights as persistent, read-only volumes in serving containers where possible.
- Pin container image tags/digests for production and review CVEs before upgrades.
- Model downloads are an explicit operator action, not an automatic startup side effect.

## Operational lifecycle

The current Compose profiles start one selected runtime at a time. Model process lifecycle (loading/unloading named models without restarting the container), GPU scheduling, telemetry and dynamic routing require a future control plane. Avoid running multiple engines against the same GPU concurrently unless memory is explicitly budgeted.

# Model serving architecture

## Scope

AI-Coder owns model-serving configuration and calls a private inference endpoint. It does not require OpenAI, Anthropic, Gemini, OpenRouter, or another hosted model API. The default profile is a portable llama.cpp server. Model files are supplied explicitly by the operator.

## Architecture

React UI -> FastAPI gateway -> provider adapter -> private Compose inference network -> selected runtime.

The `/v1` path is an OpenAI-compatible wire protocol only; the default URL points to a local Compose service, not OpenAI's cloud service.

## Current implementation

- `ChatProvider` defines streaming generation and health checks.
- `GenerationOptions` validates common sampling parameters.
- `OpenAICompatibleProvider` calls a self-hosted runtime's `/chat/completions` and `/models`.
- `INFERENCE_BACKEND` identifies the selected engine for configuration/observability.
- `GET /api/models/active` reports configured endpoint and model health.
- Compose provides CPU llama.cpp, NVIDIA vLLM/SGLang, and developer Ollama profiles.

The adapter currently supports text streaming, basic sampling (temperature, top-p, max tokens, seed, stop) and health probing. It does not yet support dynamic load/unload, discovery, cancellation propagation, queue admission, model routing/fallback, per-model feature negotiation, VRAM telemetry or persistent model profiles.

## Model profiles and capability truth

A future persistent registry should store model ID, source URI, exact revision/digest, model architecture, model license and URL, gated access, quantization, tokenizer/chat template, context/output limits, modalities, tool-call format, reasoning parameter mapping, embeddings/reranking roles, runtime compatibility, resource estimates and operator verification state.

Profiles should be distinct: general assistant, deep reasoning, software engineering, vision, embeddings and reranking. A profile is a routing preset, not proof of capability. Capabilities must be evaluated per model + runtime + version, ideally with explicit conformance probes. Never send a generic reasoning-effort field to an engine without a model-specific mapping.

## Open-source research and license review

Reviewed 2026-12-20. Re-check upstream licenses, versions and security posture before production pinning or redistribution.

| Project | Role considered | License observed | Decision |
|---|---|---|---|
| vLLM | GPU high-throughput model server | Apache-2.0 | Optional GPU profile; verify exact driver/GPU/model combination. |
| SGLang | Alternative GPU serving for agentic workloads | Apache-2.0 | Optional GPU profile; verify CUDA and model support. |
| llama.cpp | Portable GGUF CPU/GPU inference | MIT | Default portable runtime profile. |
| Ollama | Simple local development model manager | MIT | Optional developer profile. |
| OpenHands | Agent/workspace/event architecture reference | Re-check upstream package-level licenses | Study patterns; no code imported. |
| LibreChat | Multi-provider chat UX reference | MIT observed | Study UX; no code imported. |
| Open WebUI | Local model management UX reference | Current license has branding restrictions for newer code; historical portions differ | Study only; do not copy source. |
| AnythingLLM | Local LLM and RAG product reference | MIT observed | Study concepts; no code imported. |

References:
- https://docs.vllm.ai/en/latest/serving/openai_compatible_server/
- https://docs.vllm.ai/en/latest/deployment/docker/
- https://docs.sglang.ai/
- https://github.com/ggml-org/llama.cpp/tree/master/tools/server
- https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx
- https://github.com/All-Hands-AI/OpenHands
- https://github.com/LibreChat-AI/LibreChat
- https://github.com/open-webui/open-webui
- https://github.com/Mintplex-Labs/anything-llm

## Security boundaries

Runtime ports are not published to the host. The Compose inference network is internal; the API is the only service attached to both app and inference networks. Do not mount Docker socket, host home or arbitrary workspace paths into the inference container. Keep Hub tokens out of image build args, command arguments and logs; use secret injection for gated weights. Runtime API keys do not replace network isolation and application authorization.

Weights are not downloaded on API startup. llama.cpp mounts a host model directory read-only; GPU runtimes persist the Hugging Face cache volume. Pin exact image tags/digests for production.

## Operational notes

Use one runtime profile per GPU unless resources are explicitly split. Dynamic loading, unloading, queues, cancellation and routing belong in a future model-control plane; they are not simulated by this gateway.

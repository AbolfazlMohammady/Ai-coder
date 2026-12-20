# Open-Source Evaluation

**Research date:** 2026-12-20  
**Purpose:** Select patterns and libraries for AI-Coder; not a wholesale application fork. Verify exact dependency release and license text at adoption time.

## Evaluation principles

- Prefer upstream source, official documentation and repository license files.
- Reuse small, mature components behind AI-Coder-owned interfaces.
- Avoid coupling product data models to a third-party application schema.
- Review transitive dependencies, optional enterprise directories, telemetry defaults and model licenses.
- Pin exact releases/commits before implementation; this is a current research snapshot, not an evergreen legal opinion.

## Application and agent platforms

| Project | Verified direction / useful patterns | License note observed | AI-Coder decision |
|---|---|---|---|
| [OpenHands](https://github.com/All-Hands-AI/OpenHands) | Agent Server/SDK boundary; agent events, tools, workspaces, browser and terminal integrations; current architecture separates Canvas, SDK/Agent Server, client and automation. | The examined public license result identifies MIT; check repository's current canonical LICENSE before copying code. | **High-priority architecture reference.** Reuse SDK concepts or integrate Agent Server only after API/security compatibility review. Do not couple domain models to Canvas. |
| [LibreChat](https://github.com/LibreChat-AI/LibreChat) | Conversations, project instructions/files, resumable background responses, MCP, agent tools, Skills packages, isolated code-interpreter integration. | MIT license file found. | **High-priority product/UX and integration reference.** Study event lifecycle, approval UX, skills manifest and MCP UX; do not transplant app wholesale. |
| [Open WebUI](https://github.com/open-webui/open-webui) | Tools/functions, pipelines, external MCP/OpenAPI servers, knowledge and memory UX. Separates in-process functions from external tool servers. | v0.6.6+ uses Open WebUI License with branding restrictions; earlier contributions have MIT/BSD-3 terms depending on commit. | **Study patterns only by default.** Do not use current code as a white-label base unless the exact relevant files and branding obligations are acceptable. |
| [AnythingLLM](https://github.com/Mintplex-Labs/anything-llm) | Local-first workspace/RAG, connectors, agent and document ingestion concepts; useful end-to-end comparison for self-hosting. | Repository reports MIT. | **Reference for workspace/RAG workflows and onboarding.** Evaluate components individually; avoid adopting its app-specific architecture. |

### OpenHands

The current repository architecture describes a React/TypeScript Agent Canvas talking to an Agent Server implemented in the software-agent SDK. It explicitly assigns execution and sandbox responsibilities outside the Canvas. This supports AI-Coder's separation between browser/control plane and execution plane. Inspect:
- https://github.com/All-Hands-AI/OpenHands
- https://github.com/All-Hands-AI/software-agent-sdk
- https://github.com/All-Hands-AI/agent-server

Take: event-oriented agent server API, workspace boundary, event stream, SDK separation. Risk: integration footprint and evolving APIs; pin release and threat-model runtime.

### LibreChat

The current README describes background responses that can be saved/reviewed/cancelled/recovered, SDK-backed agents, MCP Apps/deferred Tool Search, resumable subagents, and Skills packages. Its docs expose MCP server attachment and SKILL.md authoring. Take: strong reference for user-facing approvals, tools palette, project context, resumable task UX. Keep our DB/run contract under AI-Coder ownership.

Official references:
- https://github.com/LibreChat-AI/LibreChat
- https://www.librechat.ai/docs/features/mcp
- https://www.librechat.ai/docs/features/skills

### Open WebUI

Its tools docs distinguish Python tools/functions executed inside Open WebUI from MCP/OpenAPI servers that run externally; this is a useful security boundary. Its current license documentation states branding conditions for v0.6.6+ and that the codebase is not OSI-approved under the newer license. Take the architectural distinction, not the current white-label code.

References:
- https://github.com/open-webui/open-webui
- https://docs.openwebui.com/features/tools/
- https://docs.openwebui.com/license/

### AnythingLLM

Use as a reference for local-first UX, workspace document processing, vector database integration and user onboarding. Its repository is MIT-licensed, but individual bundled dependencies/models have separate terms. Take: document-centric workspace UX and ingestion workflows.

References:
- https://github.com/Mintplex-Labs/anything-llm
- https://github.com/Mintplex-Labs/anything-llm/blob/master/LICENSE

## Inference engines

| Engine | Strengths and fit | Constraints / risks | Decision |
|---|---|---|---|
| [vLLM](https://github.com/vllm-project/vllm) | High-throughput GPU serving, continuous batching, OpenAI-compatible endpoints, tool-calling interfaces, deployment images. | Primarily Linux; GPU/runtime compatibility and supported architecture vary by release/model; endpoint API key does not secure every endpoint—put behind authenticated internal network/reverse proxy. | **Primary production GPU candidate** for validated models. |
| [SGLang](https://github.com/sgl-project/sglang) | High-performance serving, structured generation and efficient agent/model serving; OpenAI-compatible interface for many use cases. | Feature/model compatibility varies; benchmark versus vLLM with target workload and exact build. | **Alternative production GPU engine**; select based on actual model and performance tests. |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | MIT-licensed, GGUF quantization ecosystem, CPU and multiple accelerator backends, lightweight server; multimodal image/audio/video paths are documented. | Quantization may reduce quality; supported architecture and multimodal projector compatibility are model-specific; lower throughput than GPU-specialized serving for some workloads. | **Default local/dev/edge path** and fallback engine; strong CPU-capable option. |

Licenses checked: vLLM Apache-2.0, SGLang Apache-2.0, llama.cpp MIT. These are software licenses; model weight licenses remain separate.

## Orchestration and MCP

### LangGraph
- Low-level graph runtime for long-running stateful agents.
- Official docs describe durable execution, streaming, human-in-the-loop, persistence and checkpointing; interrupts can pause and resume with saved state.
- MIT license.
- Decision: candidate implementation for graph/checkpoint orchestration behind AI-Coder interfaces. Verify Postgres checkpoint support, idempotency and recovery semantics under fault-injection. Do not use LangChain abstractions unless needed.

References:
- https://github.com/langchain-ai/langgraph
- https://langchain-ai.github.io/langgraph/concepts/persistence/
- https://langchain-ai.github.io/langgraph/concepts/human_in_the_loop/

### Model Context Protocol
MCP standardizes JSON-RPC lifecycle/capability negotiation and server-provided tools/resources/prompts. Use official maintained SDKs and transport specifications rather than inventing an AI-Coder-only wire protocol. Begin with stdio and Streamable HTTP. Apply stricter host policy than protocol-level authorization alone.

References:
- https://modelcontextprotocol.io/specification/2025-11-25
- https://github.com/modelcontextprotocol

## Retrieval and memory

| Component | License observed | Recommendation |
|---|---|---|
| [pgvector](https://github.com/pgvector/pgvector) | PostgreSQL License | First retrieval backend; vector data stays alongside tenant metadata, joins and transactional records. |
| [Qdrant](https://github.com/qdrant/qdrant) | Apache-2.0 | Optional later backend if load/scale or indexing features justify an independent vector service. |
| [Langfuse](https://github.com/langfuse/langfuse) | MIT outside `ee/`; optional paid enterprise modules; OSS self-host docs note telemetry behavior. | Optional tracing/evaluation UI; keep OpenTelemetry as vendor-neutral core and explicitly configure telemetry. |

Memory should remain an AI-Coder domain, not be delegated wholesale to a vector store. A vector index is a derived retrieval accelerator; canonical memory rows, provenance, ACL and deletion live in PostgreSQL.

## Reuse policy

1. No wholesale fork of any of the four application platforms.
2. Any source-code reuse requires file-level provenance, license headers/notices and dependency inventory.
3. Model card, tokenizer, model weights, code and datasets can all have different licenses.
4. Keep an SBOM and a `THIRD_PARTY_NOTICES.md` as dependencies are introduced.
5. Re-run license review before every major release and before enabling commercial distribution/white-label features.

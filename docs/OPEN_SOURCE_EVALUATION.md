# Open-Source Evaluation for AI-Coder

**Review date:** 2026-12-20  
**Scope:** Architecture patterns and candidate dependencies. Not a legal opinion or complete dependency audit. Re-check exact tags, transitive packages and model terms before adoption.

## Evaluation principles

- Prefer upstream source, official documentation, release history and root license.
- Review model-weight terms separately from inference-engine licenses.
- Study architecture without importing entire applications.
- Pin a release only after compatibility, security and recovery tests.

## Product and agent references

| Project | What to study | Integration decision | License note |
|---|---|---|---|
| [OpenHands](https://github.com/OpenHands/OpenHands) and [Software Agent SDK](https://github.com/OpenHands/software-agent-sdk) | Agent Server, event/conversation model, workspace abstraction, tools and ephemeral workspaces. | Primary coding-agent architecture reference; do not copy the full product or trust local-machine mode for hostile workloads. | Verify each repository/tag license and separately licensed components before reuse. |
| [LibreChat](https://github.com/LibreChat-AI/LibreChat) | Multi-provider chat UX, MCP, agents, file/multimodal patterns and access controls. | UX/feature reference; preserve our simpler React/FastAPI architecture. | MIT reported by upstream project; confirm exact current repository and packages. |
| [Open WebUI](https://github.com/open-webui/open-webui) | Local model management, tool connections and self-host deployment. | Behavior reference only if rebranding matters. | v0.6.6+ has a branding protection clause and is not OSI-approved per upstream explainer; do not copy/rebrand without legal review. Earlier code through v0.6.5 was BSD-3-Clause per upstream. |
| [AnythingLLM](https://github.com/Mintplex-Labs/anything-llm) | Workspaces, RAG ingestion, provider/local configuration and agent extensions. | RAG/local-first reference; borrow patterns, not whole application. | Main repository reports MIT; audit optional subprojects separately. |
| [Aider](https://github.com/Aider-AI/aider) | Repository map, diff-first editing, context selection and test loops. | Adopt concepts behind internal adapters; inspect exact license before copying code. | Not approved for code reuse in this phase. |

## Inference engines

| Project | Role | Decision | License note |
|---|---|---|---|
| [vLLM](https://github.com/vllm-project/vllm) | High-throughput serving, batching and OpenAI-compatible endpoints. | Optional GPU profile; verify exact hardware, model, quantization and driver combination. | Apache-2.0 in upstream LICENSE. |
| [SGLang](https://github.com/sgl-project/sglang) | LLM and multimodal serving runtime. | Alternative GPU profile; benchmark against vLLM under equivalent workload. | Apache-2.0 in upstream LICENSE. |
| [llama.cpp](https://github.com/ggml-org/llama.cpp) | GGUF inference on CPU and supported accelerators. | Portable default candidate and CPU development profile. | MIT in upstream LICENSE. |
| [Ollama](https://github.com/ollama/ollama) | Local model lifecycle/developer UX. | Optional developer profile; not production scheduler by default. | MIT repository license; model assets retain their own licenses. |

Official serving references:
- https://docs.vllm.ai/en/latest/serving/openai_compatible_server/
- https://docs.vllm.ai/en/latest/deployment/docker/
- https://docs.sglang.ai/
- https://github.com/ggml-org/llama.cpp/tree/master/tools/server
- https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx

## Orchestration and MCP

| Project | What to study | Decision | License note |
|---|---|---|---|
| [LangGraph](https://github.com/langchain-ai/langgraph) | Stateful graph execution, checkpointers, human-in-loop interrupts and PostgreSQL persistence. | Candidate behind `AgentOrchestrator`; test crash recovery before choosing. | MIT in upstream LICENSE. |
| [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk) | Official MCP client/server, tools/resources/prompts and stdio, Streamable HTTP, SSE transports. | Preferred protocol SDK candidate behind AI-Coder permission layer. | Verify license at pinned release; SDK is not a security sandbox. |
| [OpenHands SDK](https://github.com/OpenHands/software-agent-sdk) | Agent server, event model, workspace and tool abstractions. | Targeted component reuse only after interface/license review. | Check exact repository tag and transitive packages. |

## Memory and retrieval

| Project | Use | Decision | License note |
|---|---|---|---|
| PostgreSQL + pgvector | Canonical metadata plus initial vector retrieval. | Preferred first deployment; reduces operational services. | Re-check extension version and PostgreSQL compatibility. |
| [Qdrant](https://github.com/qdrant/qdrant) | Dedicated vector database. | Add only after scale/query/tenant tests show pgvector insufficient. | Apache-2.0 repository license. |
| [Mem0](https://github.com/mem0ai/mem0) | Memory extraction/retrieval patterns. | Study and benchmark; retain user-visible governance. | Check selected repository/package license. |
| [Graphiti](https://github.com/getzep/graphiti) | Temporal entity and relationship memory. | Defer; graph DB is not justified for first vertical slice. | Check exact release license and backing-store terms. |
| [Chroma](https://github.com/chroma-core/chroma) | Lightweight vector store. | Alternative only; compare operations and ACL/query behavior against pgvector. | Verify current release license. |

## Observability and evaluation

- [OpenTelemetry](https://opentelemetry.io/): vendor-neutral tracing/metrics/logs APIs.
- [Langfuse](https://github.com/langfuse/langfuse): optional self-hosted LLM/agent tracing UI; review server and enterprise modules at selected release.
- [Promptfoo](https://github.com/promptfoo/promptfoo): evaluation and red-team harness candidate; check plugins/license at pinned version.

## Reuse policy

No source code from listed products is copied into AI-Coder by this evaluation. Before adding a dependency:
1. Pin tag/commit.
2. Save root and relevant package licenses.
3. Review notices, model-card conditions and transitive runtime licenses.
4. Run vulnerability and compatibility scans.
5. Record an ADR and add the dependency only for demonstrated need.

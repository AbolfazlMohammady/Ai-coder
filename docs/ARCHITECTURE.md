# AI-Coder Architecture

**Status:** Target architecture proposal grounded in repository inspection.  
**Reviewed:** 2026-12-20  
**Important:** This document defines boundaries and future design. It does not claim unimplemented components are live.

## 1. Executive decision

Build AI-Coder as a modular-monolith control plane with independently isolated execution components:

1. **Control plane (FastAPI):** identity, workspaces, conversations, model registry/routing, agent-run API, policy/approval, MCP/skills catalog, memory metadata, audit and web-facing event stream.
2. **Execution plane:** durable workers, inference engines and disposable workspace sandboxes.
3. **Data plane:** PostgreSQL canonical state, Redis coordination/queue/stream fanout and object storage for binary artifacts when uploads arrive.

No paid hosted LLM API is required or configured in the default deployment. Local inference is the default. Do not silently fall back to hosted providers.

## 2. Current baseline

Verified in `main`:
- React 19 + TypeScript + Vite frontend.
- FastAPI backend with Pydantic Settings and SQLAlchemy async.
- PostgreSQL 17 service with persistent volume and health check.
- Conversation/message persistence.
- Generic OpenAI-compatible text streaming adapter; current local configuration supplies an internal bearer-token placeholder.
- Liveness/readiness routes.
- Three backend test modules: health, local model configuration and mocked SSE parsing.
- Compose profiles for llama.cpp, vLLM, SGLang and Ollama. Model artifacts are operator-provided/downloaded; llama.cpp filename in the example is a placeholder.

Not verified as working in this review: actual model load, GPU passthrough, successful end-to-end inference against an installed model, throughput benchmarks or deployment-host hardware.

Important limitations:
- Conversation/message tables do not carry user/workspace ownership; authentication is absent.
- Startup currently calls SQLAlchemy `create_all`; migration lifecycle is not present.
- API inference is request-bound; no durable queue/worker/run checkpoints or replayable event store exist.
- Provider contract is text-stream-only; it lacks normalized tool-call, multimodal, cancellation, usage and capability contracts.
- No Redis/worker/sandbox/MCP runtime/skills marketplace/object store/OTel stack is present as a runnable Compose service.
- Frontend has a chat shell and placeholder sections for advanced capabilities.
- Tests were inspected but not executed by this GitHub review.

## 3. Target topology

```mermaid
flowchart TB
  Browser[React Web App] --> Proxy[Reverse Proxy and TLS]
  Proxy --> API[FastAPI Control Plane]
  API --> PG[(PostgreSQL)]
  API --> Redis[(Redis)]
  API --> Policy[Policy and Approval]
  API --> Registry[Model and Tool Registry]
  Worker[Durable Agent Worker] --> PG
  Worker <--> Redis
  Worker --> Gateway[Inference Adapter Gateway]
  Gateway --> VLLM[vLLM]
  Gateway --> SGL[SGLang]
  Gateway --> Llama[llama.cpp]
  Worker --> MCP[MCP Manager]
  Worker --> Supervisor[Sandbox Supervisor]
  Supervisor --> Runtime[Isolated Ephemeral Workspace]
  Worker --> Memory[Memory and Retrieval]
  Memory --> PG
  API --> OTel[OpenTelemetry]
  Worker --> OTel
```

Only web/reverse proxy is public ingress. DB, Redis, worker, inference and sandbox remain private. Engine profiles are alternatives; they are not intended to run simultaneously on the same GPU by default.

## 4. Module boundaries

| Module | Responsibility |
|---|---|
| Identity & Access | users, sessions, API tokens, roles and authorization |
| Workspaces | membership, project metadata and repository bindings |
| Conversations | threads, messages, attachments and event history |
| Model Registry | model artifacts, revisions, roles, capabilities and lifecycle |
| Inference Gateway | adapters, normalized requests, streaming, errors and health |
| Agent Runtime | plans, state transitions, checkpoints, retries, cancellation and verification |
| Tool Registry | tool manifests, schemas, permissions and invocation |
| MCP Manager | server configuration, protocol lifecycle and safe discovery |
| Skills | versioned instruction packages, provenance and scope |
| Memory & Retrieval | ingestion, chunking, indexes, retrieval, provenance and deletion |
| Sandbox Supervisor | provisioning, quotas, lifecycle and artifact extraction |
| Audit & Policy | authorization, approvals, audit events and redaction |
| Observability & Evals | traces, metrics, test datasets and evaluator results |

Keep modules in FastAPI initially. Use typed internal interfaces and avoid service-to-service HTTP calls inside the monolith.

## 5. Model and inference contracts

A provider-independent adapter should expose:
- capability discovery and health;
- generation and streaming with cooperative cancellation;
- typed messages/content parts (text, image/document references where supported);
- typed tool declarations and tool-call outputs;
- structured output constraints;
- usage/latency/finish metadata and normalized error taxonomy;
- model ID and immutable profile snapshot.

OpenAI-compatible APIs are useful transports, not proof that each model/runtime supports identical tools, vision, JSON schema or cancellation.

Profiles: `general_reasoning`, `coding`, `vision`, `embedding`, `reranker`. Each includes revision/hash, engine, quantization, context/output limits, modalities, tool-call behavior, license and hardware evidence.

Lifecycle: `discovered → validating → downloading → ready → serving → degraded | stopped | failed`. Validate license, hash and engine compatibility before enabling; keep weights on persistent model volumes.

## 6. Durable agent runtime contract

A task that may use tools is a persisted `AgentRun`, not a long HTTP handler.

Suggested states:
`queued → planning → running → awaiting_approval → running → verifying → completed | failed | cancelled`.

Persist:
- IDs/owner/workspace/conversation/parent run;
- state version, idempotency key, lease owner/expiry, attempt;
- immutable model profile and effective policy snapshot;
- plan revisions and acceptance criteria;
- sequenced typed events with timestamp and trace ID;
- tool calls, validated args, permission/approval, bounded output;
- checkpoint reference, cancellation and timeout state;
- verification evidence, final response and model usage metadata.

The worker persists every observation before proceeding. Retries are bounded and apply only to classified transient/idempotent operations. Approval gates external side effects. Browser SSE replays persisted events by sequence and does not own run lifetime. Restart must reclaim expired leases and resume from a checkpoint.

Use LangGraph as a candidate behind an `AgentOrchestrator` port, not as the product domain model. Select only after PostgreSQL checkpoint/recovery integration tests.

## 7. Tools, MCP, skills and plugins

Every invocation uses:
`manifest → JSON Schema validation → authentication → authorization → approval → invocation → bounded/redacted output → audit`.

Permission classes: `read_only`, `workspace_write`, `network`, `external_side_effect`, `admin`.

MCP: implement standard client interoperability, starting with stdio and Streamable HTTP. Apply executable allowlists for stdio; TLS, destination allowlists and SSRF protections for HTTP; per-server tool allowlists, auth scope, deadlines, output caps, rate limits and audit. Treat remote descriptions/results as untrusted.

Skill: a versioned `SKILL.md` instruction bundle with publisher/license/source/hash/required permissions/scope. Never auto-execute scripts in a skill. Plugin: an installable integration manifest that may package MCP servers/tool adapters and settings; do not import arbitrary plugin code into the API process.

## 8. Memory and RAG

Start with PostgreSQL full-text search and pgvector after the retrieval subsystem exists. Pipeline:
`ingest → parse → chunk → attach ACL/provenance → embed → hybrid retrieval → optional rerank → context pack`.

Scope every record and chunk by user/workspace/project. Expose inspect/edit/export/delete. Rebuild or remove derived embeddings when source records are removed or embedding revision changes. Add Qdrant only when measured query/scale requirements justify it.

## 9. Multimodal

Represent message content as ordered typed parts, not a string-only field. Store binary assets in object storage with hash, MIME type, size, owner/workspace ACL, parser status, retention and malware status. Images go only to a vision profile whose model/runtime were tested. Document extraction is a separate parser pipeline. Defer audio/video until selected model/runtime and frontend support are verified.

## 10. Coding sandbox

API and worker must never execute model-generated shell in their own containers or on host. Sandbox requirements:
- disposable runtime, non-root user and read-only base image;
- scoped workspace mount only;
- no Docker socket, privileged mode or host namespaces;
- seccomp/AppArmor or equivalent;
- CPU/RAM/process/disk/wall-clock limits;
- network disabled by default, egress allowlist only with approval;
- no ambient secrets, bounded output, artifact allowlist and cleanup.

For hostile multi-tenant execution, use microVM or dedicated sandbox hosts; Docker alone is not a complete isolation boundary.

## 11. Frontend and API

Keep React + TypeScript + Vite. Feature areas: chat, projects, run timeline, approvals, model picker, attachments, tools/MCP, skills, settings and admin. Render typed events, never parse assistant prose for controls.

API namespaces:
- `/api/v1/conversations`
- `/api/v1/runs`
- `/api/v1/models`
- `/api/v1/workspaces`
- `/api/v1/tools`
- `/api/v1/mcp-servers`
- `/api/v1/skills`
- `/api/v1/memory`

SSE supports replay initially. WebSocket is reserved for interactive terminal needs.

## 12. Identity, isolation and security

Add authentication and workspace membership before multi-user exposure. Tenant-owned rows must carry workspace/owner scope and every query must enforce it. Use default-deny policies. Store secrets encrypted or in an external secret store with master key kept outside DB. Hash API tokens. Audit auth, permission changes, approvals, tool invocations, file access and model routing. Never log secrets or raw user content by default.

## 13. Observability and evaluation

OpenTelemetry traces cross API → worker → model → tool → sandbox. Structured logs carry request/run/workspace/trace identifiers and avoid prompts/secrets. Metrics include request latency, TTFT, tokens/sec, queue depth/age, run outcome/cancel/retry, tool outcomes, approval wait, sandbox resources, DB pool and GPU metrics.

Evaluation dimensions: model capability, tool-call schema accuracy, coding task pass rate, agent verification correctness, recovery, multilingual retrieval, multimodal accuracy, tenant isolation and prompt-injection/sandbox red-team. Record exact model revision, hardware, quantization, engine image and commands. Never invent scores.

## 14. Deployment phases

- Local CPU: web/API/PostgreSQL plus optional llama.cpp. Add worker/Redis only when implemented.
- Single GPU: same core plus one supported inference profile; isolate GPU runtime and sandbox.
- Production: add Redis, worker, sandbox, reverse proxy/TLS, object storage and OTel/metrics with health checks, named volumes, resource limits, backups and secrets.
- Multi-node: only after observed needs; externalize DB/cache/object storage, worker pools, GPU pools and sandbox hosts. Do not introduce Kubernetes prematurely.

See DEPLOYMENT.md, SECURITY.md, OPERATIONS.md, TESTING.md, MODEL_STRATEGY.md and OPEN_SOURCE_EVALUATION.md for detailed contracts.

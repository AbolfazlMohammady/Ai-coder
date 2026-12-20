# AI-Coder Architecture

**Status:** Architecture proposal, grounded in repository inspection on 2026-12-20.  
**Scope:** Target architecture and subsystem contracts. This document does not claim these systems are implemented.

## 1. Executive decision

Build AI-Coder as a **modular monolith control plane** with two separately isolated execution planes:

1. **Control plane (FastAPI):** identity, workspaces, conversations, model registry/routing, agent-run API, policy/approval, MCP/skills catalog, memory metadata, audit, and web-facing streaming.
2. **Execution plane:** durable worker processes, inference servers, and disposable workspace sandboxes. These run as separate containers/processes with constrained permissions and internal networking.

Keep PostgreSQL as the system of record. Add Redis for queue coordination, leases, cancellation signals, and ephemeral stream fan-out. Add an S3-compatible object store only when attachments/artifacts are introduced. Start with PostgreSQL + pgvector for retrieval; do not introduce a second vector database until measured workload justifies it.

No paid hosted LLM API is required or configured in the default deployment. A hosted adapter may be an explicit, disabled-by-default optional extension, but local inference is the supported baseline.

## 2. Current repository baseline

Inspected the public `main` branch tree and source files: README, PROJECT_CONTEXT, Compose, .env.example, backend settings/db/models/provider/router/schemas/tests/Dockerfile, and frontend package/App/styles/Dockerfile.

Existing:
- React 19 + TypeScript + Vite frontend.
- FastAPI backend, Python 3.12 image, Pydantic Settings.
- SQLAlchemy async models for Conversation and Message.
- PostgreSQL 17 Compose service with persistent volume and health check.
- One generic OpenAI-compatible streaming provider adapter.
- Chat history persistence and SSE token deltas.
- Liveness/readiness endpoints and one health test.

Important gaps verified in source:
- Default model URL is `https://api.openai.com/v1`; default model is `gpt-4.1-mini`.
- README instructs users to set `LLM_API_KEY`; provider raises a configuration error without it.
- Provider interface only streams text; it has no typed tool calls, structured output, multimodal parts, usage, capability metadata, or cancellation contract.
- Conversation/message tables have no user/workspace ownership. There is no authentication.
- Startup calls `Base.metadata.create_all`; Alembic migrations are absent.
- Compose has only web, API, and DB: no Redis, worker, model server, object store, sandbox, or tracing.
- The API performs inference from the request streaming coroutine; no durable task queue or persisted run state.
- Error streaming exposes RuntimeError text to the client and no durable error/event record is stored.
- Frontend has a chat shell; Projects, Tools & Skills, attachments and settings are placeholders.
- One health test exists; no test suite evidence was run as part of this architecture research.

## 3. Target topology

```mermaid
flowchart TB
  Browser[React Web App] -->|HTTPS / SSE or WebSocket| API[FastAPI Control Plane]
  API --> PG[(PostgreSQL: canonical state)]
  API --> Redis[(Redis: queue, leases, stream fanout)]
  API --> Obj[(S3-compatible object storage)]
  API --> Policy[Policy and Approval Engine]
  API --> Registry[Model and Tool Registries]
  Worker[Durable Agent Worker] --> PG
  Worker <--> Redis
  Worker --> Gateway[Inference Gateway / Adapter Layer]
  Gateway --> VLLM[vLLM]
  Gateway --> SGL[SGLang]
  Gateway --> Llama[llama.cpp]
  Worker --> MCP[MCP Client Manager]
  Worker --> Sandbox[Sandbox Supervisor]
  Sandbox --> Runtime[Ephemeral Workspace Container]
  Worker --> Memory[Memory and Retrieval]
  Memory --> PG
  API --> OTel[OpenTelemetry]
  Worker --> OTel
  Gateway --> OTel
```

The inference engines are alternative serving targets, not mandatory simultaneous dependencies. Operator picks one or more profiles based on hardware and model compatibility. The gateway normalizes their transport without erasing model-specific capabilities.

## 4. Backend module boundaries

Keep these modules inside the current FastAPI codebase initially; expose internal Python interfaces and typed DTOs rather than internal HTTP calls.

| Module | Owns | Must not own |
|---|---|---|
| Identity & Access | users, sessions, API tokens, roles, authorization checks | model prompts |
| Workspaces | workspace membership, project metadata, repository bindings | shell execution |
| Conversations | threads, messages, attachments, event history | inference provider specifics |
| Model Registry | model artifacts/IDs, profiles, capabilities, engine endpoint, lifecycle status | user conversation content |
| Inference Gateway | adapters, request normalization, streaming, capability negotiation, health | agent loop policy |
| Agent Runtime | plans, run state transitions, checkpoints, retries, cancellation, verification | direct unrestricted shell |
| Tool Registry | tool manifests, schemas, permissions, invocation adapters | bypassing policy |
| MCP Manager | server configuration, protocol lifecycle, discovery, tool/resource/prompt bridge | unreviewed privilege grants |
| Skills | versioned instruction bundles, scope, provenance, assets | executable code autostart |
| Memory & Retrieval | ingestion, chunking, indexes, retrieval, provenance, deletion | arbitrary global context |
| Sandbox Supervisor | provisioning, limits, lifecycle, artifact extraction | secrets by default |
| Audit & Policy | authorization decisions, approvals, audit events, redaction | mutable tool execution |
| Observability & Evals | traces, metrics, test datasets and evaluator results | source-of-truth business records |

## 5. Inference and model lifecycle

### Internal interfaces

Define a provider-independent `ModelAdapter` contract with:
- `capabilities()` and `health()`.
- `generate(request, cancellation_token)` and `stream(request, cancellation_token)`.
- Typed message content parts (text, image reference, document reference, audio/video only when supported).
- Typed tool declarations and tool-call outputs.
- Structured output constraints where available.
- Usage/latency/finish metadata, provider error taxonomy, retryability.
- Model ID and immutable model-profile snapshot for each run.

Implement independent adapters for vLLM, SGLang, and llama.cpp. They can initially use their OpenAI-compatible endpoints, but normalize features and errors in our internal contract. A compatibility endpoint is transport—not a promise that every model supports every feature.

### Model roles

Registry supports named profiles: `general_reasoning`, `coding`, `vision`, `embedding`, `reranker`, plus operator-defined profiles. Profiles include model ID/revision, engine, quantization, context limit, max output, modalities, tool-call reliability notes, license record, hardware requirements and routing policy.

### Lifecycle states

`discovered → validating → downloading → ready → serving → degraded | stopped | failed`. Validate checksums/revisions and license metadata before enabling. Expose unload/reload and health state to operators. Model files live on persistent model volumes, never in the app image.

## 6. Durable agent runtime

Every user request that may use tools becomes an `AgentRun`, not a long-lived HTTP handler.

Suggested states:
`queued → planning → running → awaiting_approval → running → verifying → completed | failed | cancelled`.

Persist:
- run, user, workspace, conversation and parent/subagent IDs;
- state version, idempotency key, lease owner/expiry, attempt count;
- model profile snapshot and effective policy;
- plan revisions and acceptance criteria;
- typed events (sequence number, timestamp, payload, trace ID);
- tool invocation, validated arguments, permission decision, approval and bounded output;
- checkpoint reference, cancellation request and timeout;
- verification commands/results/evidence, final answer, token/latency metadata.

Agent loop:
1. Build bounded context and acceptance criteria.
2. Ask reasoning/coding profile to propose a typed plan.
3. Validate plan and policy.
4. Execute one bounded step/tool call.
5. Persist observation and event before next decision.
6. Retry only classified transient failures with bounded exponential backoff and idempotency.
7. Pause for approval when required.
8. Verify outcomes through tests/diff/runtime checks.
9. Persist terminal state and evidence.

Use LangGraph as a candidate orchestration/checkpoint engine behind an `AgentOrchestrator` port, not as the domain model. Compare a small hand-built persisted state machine against LangGraph before locking the dependency. If LangGraph is used, test checkpoint crash recovery and interruption/resume against Postgres in integration tests.

Streaming is a view over persisted events. Disconnecting a browser must not kill the run. Reconnect uses `GET /runs/{id}/events?after={seq}` or equivalent replay cursor. Cancellation is a durable state transition plus cooperative cancellation token; hard-stop the sandbox process when cooperative shutdown exceeds a configured grace period.

## 7. Tool, MCP, skill and plugin architecture

### One invocation pipeline

All built-in and external tools pass through:
`ToolManifest → SchemaValidation → Authorization → Approval(if needed) → Invocation → OutputBound/Redaction → Audit`.

Tool permission classes: `read_only`, `workspace_write`, `network`, `external_side_effect`, `admin`. Tool manifest contains stable ID/version, input/output JSON Schema, publisher/source/license, permission class, required scopes, timeout, idempotency policy, network requirements, and enablement scope.

### MCP

Implement MCP client compatibility for stdio and Streamable HTTP first. Discover tools/resources/prompts and negotiate protocol versions/capabilities. Apply per-server allowlists, TLS, credentials scoped to a server, timeouts, output-size limits, rate limits, audit and trust labels. Stdio commands require administrator-defined executable allowlists and run in restricted processes. Treat every MCP result as untrusted content, never as system instructions.

### Skills

A skill is a versioned `SKILL.md` instruction package with manifest metadata, source, publisher, license, checksum, supported agents, triggers, required tools and installation scope. Review diffs and permissions before update. Loading a skill must not automatically execute bundled scripts.

### Plugin distinction

A plugin is an installable integration bundle. It may declare one or more MCP servers or tool adapters plus settings and UI metadata. It is not equivalent to a skill or an agent role. No remote arbitrary plugin code is imported into the API process.

## 8. Memory and RAG

Canonical metadata and source chunks remain in Postgres. Initial vector extension: pgvector. Retrieval pipeline:
`ingest → parse → chunk → attach ACL/provenance → embed → hybrid lexical/vector retrieve → optional rerank → context pack`.

Use separate namespaces/ACL filters for global, user, workspace and project scope. Every retrieved chunk must include source ID, path/URL, version, timestamps and access check. Embeddings are derived data and must be deleted/rebuilt when source records are deleted or model version changes.

Memory layers: current thread/run checkpoint, user preferences (explicit opt-in), project facts/decisions, episodic task outcomes, semantic document index. Add promotion/demotion rules and inspect/edit/export/delete controls. Never store secrets or sensitive personal data in memory.

Choose Qdrant only when measured collection size, isolation, ingestion throughput or query latency demonstrates pgvector is insufficient. Qdrant is a standalone Apache-2.0 option.

## 9. Multimodal data plane

Represent message content as ordered typed parts, not a string-only column. Store binary assets in object storage with metadata, content hash, MIME type, size, uploader, workspace ACL, parser status, retention and malware scan result. Documents flow through parser/OCR adapters; images go to vision model profiles only when supported. Audio/video are deferred until selected serving engines and UI support are evaluated. Never assume a model supports vision just because the engine can accept a multimodal request.

## 10. Coding sandbox and execution security

API and worker must never execute model-generated shell in their own containers or on the host. A sandbox supervisor creates disposable containers or dedicated runtime instances with:
- non-root UID, read-only base image, scoped workspace mount;
- no Docker socket, no privileged mode, no host PID/network namespace;
- seccomp/AppArmor or equivalent policy;
- CPU, memory, process, disk and wall-time quotas;
- network disabled by default; optional egress allowlist by approval;
- no ambient secrets; short-lived secret injection only for approved tasks;
- bounded stdout/stderr and artifact export allowlist;
- cleanup, timeout and kill escalation;
- immutable audit of commands, exit codes and resource usage.

For hostile multi-tenant code execution, use a stronger isolation boundary (dedicated VM/microVM or managed sandbox host); ordinary Docker containers alone are not a complete hostile-code security boundary.

## 11. Frontend and API architecture

Frontend remains React + TypeScript + Vite initially. Split UI into features: chat, projects, run timeline, approvals, model picker, attachments, tools/MCP, skills, settings and admin. Consume typed API contracts and persisted event stream. Render tool activity and plans as structured timeline events; never parse assistant prose for control flow.

API versioning:
- `/api/v1/conversations`, `/api/v1/runs`, `/api/v1/models`, `/api/v1/workspaces`, `/api/v1/tools`, `/api/v1/mcp-servers`, `/api/v1/skills`, `/api/v1/memory`.
- SSE for event replay initially; use WebSocket only if bidirectional interactive terminal needs it.
- OpenAPI schemas generated from Pydantic and contract snapshots checked in CI.

## 12. Identity, authorization and tenant isolation

Introduce users, workspaces and membership roles before enabling public access. Every tenant-owned table includes `workspace_id`; user-private records also carry `owner_user_id`. Queries scope in repositories/services, not only in routes. Use PostgreSQL row-level security as defense in depth after policy is stable. Encrypt session/secret material at rest; hash API tokens; store integration secrets in a secret store or encrypted DB with master key supplied outside DB.

Default deny. Separate operator/admin functions from normal user access. Add audit events for auth, permission changes, approvals, tool invocations, file access and model routing. Never place secrets in logs or traces.

## 13. Observability and evaluation

Use OpenTelemetry for traces across API → run worker → model adapter → tools → sandbox. Structured logs include run ID, workspace ID (non-sensitive), trace ID, model profile ID and event sequence. Metrics: queue depth/age, run outcome, cancellation, time to first token, tokens/sec, model errors, tool success/failure, sandbox resource use, approval wait time and retrieval quality.

Evaluation layers:
- model capability harness (tool JSON accuracy, structured output, coding/reasoning/vision sets);
- agent task harness (plan adherence, tool success, recovery, verification correctness);
- security red-team tests (prompt injection, path traversal, SSRF, shell escape attempts, secret exfiltration);
- product regression tests (event replay, cancellation, resume, tenant isolation).
Keep benchmark datasets and scores versioned with model revision, quantization, hardware, serving engine and exact command. Never compare numbers across differing conditions without caveat.

Langfuse OSS can be evaluated as an optional trace/evaluation UI; OpenTelemetry remains the vendor-neutral instrumentation contract. Check telemetry defaults and optional commercial-only modules before deployment.

## 14. Deployment topology

### CPU-only / development
web, api, postgres, redis, worker, llama.cpp server with a small quantized model; sandbox runner disabled or local-only.

### Single GPU host
web, api, postgres, redis, worker, selected inference engine (vLLM or SGLang for supported NVIDIA/AMD deployments; llama.cpp for GGUF/CPU and edge), sandbox runner, optional object store. Keep inference and sandbox networks separate from public ingress.

### Multi-node later
Postgres/Redis/object storage externalized; stateless API replicas; durable worker pool; one or more GPU inference pools with independent model profiles; dedicated sandbox hosts. Do not introduce Kubernetes before operational need is demonstrated.

Production Compose must include health checks, named persistent volumes, resource limits, non-root users where possible, secrets injection, backup/restore procedures and internal-only DB/cache/model/sandbox ports.

## 15. Explicit non-goals for this phase

No foundation-model training, no unconditional hosted API dependency, no claim of Claude parity, no arbitrary plugin execution in the control plane, no unrestricted shell, no early microservice decomposition, and no UI rewrite before the agent/runtime contracts are accepted.

## 16. Acceptance criteria for architecture phase

- Five documents in `docs/` reviewed together.
- Explicit model/tool/run/event interfaces approved before implementation.
- Self-hosted profile starts without cloud API keys.
- Model adapter conformance tests pass for each supported engine.
- Runs survive API process/browser disconnect and can resume after worker restart.
- Tenant isolation, approval and sandbox boundary tests exist before public exposure.
- Claims in README and deployment docs match tested functionality.

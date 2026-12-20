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


## 15. CYCLE-02 implementation traceability (observed source state)

Source reviewed on 2026-12-20 after A2's inference-hardening and explicit-mode commits. Source presence is not runtime verification. Status vocabulary is defined in AGENTS/README.md.

| Capability | Observed implementation / evidence | Status | Owner / dependency |
|---|---|---|---|
| Web chat shell | frontend/src/App.tsx; React + Vite. A4 owns frontend and Figma. | IMPLEMENTED_UNVERIFIED (owner reports cycle work complete; no build/browser evidence visible to A1) | A4; preserve its work |
| Conversation persistence | backend/app/models.py: Conversation, Message; backend/app/routers/conversations.py: list/create/messages/chat | IMPLEMENTED_UNVERIFIED | A3; requires later identity scope |
| Local inference configuration | backend/app/config.py: INFERENCE_MODE and self-hosted backend validation; provider registry selects mock or local | IMPLEMENTED_UNVERIFIED | A2 |
| Demo mock | backend/app/providers/mock.py; registry and model router expose deterministic demo mode with explicit not-an-AI-model labelling | IMPLEMENTED_UNVERIFIED | A2; demo/test only |
| Local inference service | compose.yaml: llama.cpp in cpu profile; placeholder GGUF path until operator supplies a file; Compose mode wiring still requires A6 integration | IMPLEMENTED_UNVERIFIED; real model not verified | A2 + A6 |
| Provider transport | backend/app/providers/base.py; openai_compatible.py has bounded concurrency, connect/read/overall deadlines, typed failures and strict SSE parsing | IMPLEMENTED_UNVERIFIED; text-only protocol adapter | A2; not OpenAI-hosted service |
| GPU engines | compose.yaml: vLLM/SGLang optional profiles | IMPLEMENTED_UNVERIFIED; no GPU passthrough test | A2/A6 |
| Health | backend/app/main.py liveness/readiness; model router/provider health | IMPLEMENTED_UNVERIFIED; DB readiness is not inference readiness | A2/A6; D-017 |
| Authentication / sessions | No user/session/auth model or auth dependency in inspected backend | NOT_STARTED | A3 |
| Workspace / tenant authorization | Conversation and Message have no owner/workspace columns; knowledge scope strings are not auth | NOT_STARTED | A3 + A5 |
| Schema migrations | backend/app/main.py executes Base.metadata.create_all in lifespan; no Alembic tree/config found | NOT_STARTED | A3; D-012 |
| Durable runs / worker / replay / cancel | No AgentRun/RunEvent/checkpoint lifecycle or replay/cancel endpoint found in inspected paths | NOT_STARTED | A3; D-013 |
| Typed tool calls / tool registry | Provider contract returns text deltas; no invocation registry or permission enforcement found | NOT_STARTED | A2 + A3; D-014 |
| MCP runtime | No MCP client/server manager or real protocol execution found | NOT_STARTED | A3; D-014 |
| Skills runtime | No skill catalog/loader/scope or policy enforcement found | NOT_STARTED | A3 |
| Sandbox / coding workspace | No restricted command runner; do not execute model-produced shell in API or host | NOT_STARTED | A6 + A3; D-015 |
| Knowledge source/chunk persistence | backend/app/knowledge/models.py defines KnowledgeSource/KnowledgeChunk/MemoryRecord; service/extraction/chunking code exists | IMPLEMENTED_UNVERIFIED | A5; migrations currently absent |
| Lexical retrieval | backend/app/knowledge/retrieval.py has lexical scoring and optional in-memory embedding similarity; not a persisted vector index | IMPLEMENTED_UNVERIFIED; lexical primitive only | A5 |
| Embedding persistence / vector RAG | No pgvector column, extension or migration found; embeddings are not persisted | NOT_STARTED | A5 + A2 + A3 |
| File upload API / object storage | No authenticated upload endpoint or object-storage runtime found | NOT_STARTED | A5 + A6 |
| Vision / multimodal inference | Provider is still text-streaming; no image content path or vision capability negotiation | NOT_STARTED | A2 + A5 |
| Model provider tests | tests/model/test_provider.py: isolated httpx.MockTransport cases; tests/model/test_mode_config.py added by A2 | IMPLEMENTED_UNVERIFIED; source exists, not executed in this review | A2/A6 |
| Test harness / Windows E2E | Root tests/ exists; no executed PowerShell/Docker/pytest/npm output available to A1 | BLOCKED for this review | A6 + owner |

### Evidence boundary

The source paths above were read from GitHub main. This review cannot inspect a local clone's uncommitted changes, run PowerShell, invoke Docker Desktop, load a model artifact, perform browser QA or establish the owner's CPU/RAM/GPU. No test is marked TESTED_PASS. A GitHub ref/tree inspection is not equivalent to git status or git fetch origin in the owner's clone.

### Minimal local operating envelope

- Windows 11 + Docker Desktop is the target; no dedicated server is assumed.
- Keep the base graph minimal. Add workers, Redis, vector store, telemetry, browser automation and sandbox only when the corresponding code path is active and resource cost justified.
- Inference modes must be explicit. Mock is deterministic demo/test only and visibly identified as not an AI model; local mode uses an operator-supplied artifact. Compose mode wiring remains an A6 integration task.
- Never download model weights on startup. Exactly one inference engine profile at a time; GPU services are opt-in.
- CPU/RAM limits and model-size recommendation must be measured on the owner's hardware before values are prescribed. Keep context, output and concurrency bounded; do not invent hardware benchmarks.
- API readiness currently verifies database access only. It must not be interpreted as proof that the configured inference server is reachable or chat is usable.

## Final integration source update — 2026-12-20

Later commits on main integrate the A4 frontend workspace and A5 knowledge/parser fixes. This section supersedes earlier CYCLE-02 statements that those source changes are absent.

| Capability | Latest source evidence | Status | Remaining acceptance gap |
|---|---|---|---|
| Frontend chat integration | frontend/src/api/client.ts, sse-parser.mjs, hooks/useChatWorkspace.ts, App.tsx and styles.cycle02.css | IMPLEMENTED_UNVERIFIED | no npm ci/build or full-repo browser QA; no package-lock.json; no durable run UI integration |
| Frontend tests | tests/frontend/sse-parser.test.mjs and frontend-contract.test.mjs | IMPLEMENTED_UNVERIFIED | A4 reports 13/13 passed in extracted patch workspace; rerun in complete repo and Windows checkout |
| Figma | Editable file and seven frames recorded in AGENTS/AGENT-04.md | IMPLEMENTED_UNVERIFIED | mobile frame 3:274 has clipped/duplicated header and offset content; correction remains |
| Local model provider | bounded concurrency/deadlines, typed errors, strict SSE | IMPLEMENTED_UNVERIFIED | no local pytest/Ruff or real inference execution |
| Mock/local mode | INFERENCE_MODE default mock, validation, labelled deterministic demo and local-only registry | IMPLEMENTED_UNVERIFIED | Compose does not inject INFERENCE_MODE/INFERENCE_BACKEND |
| Durable runs | AgentRun/RunEvent/RunCheckpoint, digest-bound idempotency, interruption event/recovery, run API and fixed math.add tool | IMPLEMENTED_UNVERIFIED | SQLite tests only; PostgreSQL/recovery/concurrency/cancel races unverified |
| Alembic | explicit DDL migration restricted to Agent Runtime tables; startup create_all removed | IMPLEMENTED_UNVERIFIED | clean/existing PostgreSQL adoption and manual stamp workflow not tested |
| Knowledge ingestion/retrieval | validated caller-transactional idempotent ingestion, scoped CRUD and lexical provenance | IMPLEMENTED_UNVERIFIED | project pytest suite not executed; ScopeRef not authorization |
| Parser/chunking | Windows path normalization, actual newline/tab delimiters, newline-aware chunking | IMPLEMENTED_UNVERIFIED | edge tests added but not executed |
| Embeddings/vector RAG | no persisted vector or pgvector migration | NOT_STARTED | embeddings are not persisted |
| Vision | adapter protocol/extraction helper only; no real local vision provider | NOT_STARTED | no image model runtime |
| Windows test harness | tests/run-tests.ps1 absent | NOT_STARTED | A6 owns runner |
| Compose default mock | no explicit inference mode/backend injection | NOT_STARTED | default Docker startup not acceptance-ready |
| Windows/Docker execution | no owner-run PowerShell/Docker output; no successful CI evidence observed | BLOCKED | final owner/A6 acceptance run required |

### Verification evidence from agent ledgers

- A4 reports 13 frontend Node tests passed in its extracted patch workspace. This is not a full-repository npm build or browser acceptance result.
- A5 reports pytest version probe exit 0, Ruff probe exit 1 because Ruff is absent, git status/log exit 128 because the execution folder is not a checkout, and git clone exit 128 because DNS failed. The project pytest suite did not run.
- A3 reports pytest, Ruff, Alembic/PostgreSQL and Docker commands not run.
- A2 reports provider/config test suites not run and no real GGUF loaded.
- A6 PowerShell runner and Compose validation have not been delivered in the inspected tree.

### Remaining integration blockers

1. A6 must explicitly wire mock/local mode in Compose, keep the default no-download and low-resource path, create tests/run-tests.ps1, ignore local tests/results output and audit ports/network/mounts/secrets.
2. A4 must correct Figma frame 3:274, add package-lock.json if using npm ci, and verify npm build/browser/mobile in the complete checkout. Its UI does not yet wire AgentRun APIs.
3. A3 must verify migration adoption and durable worker behavior against PostgreSQL, including competing leases, process restart, monotonic events and cancellation races.
4. A5 source and tests are integrated; remaining is actual pytest execution and future auth/tenant scope integration. No pgvector or vision is claimed.
5. Owner must run the final Windows + Docker Desktop acceptance suite and provide evidence before CYCLE-02 is DONE.
## 16. CYCLE-03 background jobs and observability contracts
## 16. CYCLE-03 background jobs and observability contracts

**Decision record:** [ADR-018 — Optional Celery Workloads and Observability](ADR/ADR-018-celery-observability.md). This section defines implementation contracts; it does not assert that the new services or metrics are already implemented.

### Workload boundaries

| Workload | Execution owner | Durable source of truth | Queue / dispatch |
|---|---|---|---|
| AgentRun lifecycle, replay, cancel and recovery | Existing PostgreSQL-backed AgentRun worker (A3) | PostgreSQL AgentRun, RunEvent, RunCheckpoint | PostgreSQL polling + leases; not Celery |
| Knowledge ingestion/extraction/chunking | Celery task handler (A5 domain logic; A3 task infrastructure) | PostgreSQL job/source/chunk status; object storage only when introduced | Redis broker via transactional outbox |
| Future embedding/index refresh or bounded batch evaluation | Separate Celery task only after scoped contract and resource budget | PostgreSQL metadata/status | Redis broker via transactional outbox |
| Short metadata/read/API operations | FastAPI request handler | PostgreSQL | No queue |

Do not create a second Celery dispatch path for AgentRun. A3's current AgentRun lease, digest-bound idempotency, persisted event sequence, replay and cancellation semantics remain independent of Redis availability. A3 must add Celery without changing these guarantees or moving AgentRun ownership.

### Celery task contract

- PostgreSQL owns durable job identity and user-visible status. Redis is a broker, not the job database.
- A3 provides task registration/configuration and a transactional outbox: the job row and outbox row commit atomically; a restart-safe dispatcher publishes and retries unpublished rows.
- Celery delivery is at-least-once. Handlers are idempotent by durable job ID and content/scope digest. Duplicate messages must not duplicate source/chunk writes.
- Messages carry bounded IDs/metadata only. Do not send file bytes, prompts, credentials, raw extracted text or unrestricted serialized objects through Redis.
- Workers reload authoritative data, validate scope, use short DB transactions for claim/status/result, and never hold a DB session while parsing or doing expensive work.
- JSON-only task/result serialization; no pickle. Retries are bounded and limited to classified transient failures, with exponential backoff/jitter. Configure late acknowledgements, worker-loss requeue and soft/hard deadlines explicitly and test them.
- Persist sanitized failure codes/messages and terminal status in PostgreSQL. Redis result retention is not product history.
- If the broker is unavailable, do not claim a task is running. Keep a durable queued/outbox state for retry or return an explicit retryable error; never silently execute synchronously or switch to mock work.
- Celery Beat is deferred until a real recurring workload exists.

### Service profiles

- Default: db + api + web only.
- workers: Redis + Celery worker + Flower. No Beat by default.
- observability: Prometheus + Grafana + PostgreSQL exporter + Redis exporter + application/worker scrape targets.
- Combined operation uses both workers and observability profiles. No model service is started as a side effect.
- Redis, exporters, Prometheus and worker services have no public host ports. Flower and Grafana bind to 127.0.0.1 by default. No Docker socket mount.
- Production service images must be pinned to explicit tested versions/digests; unbounded latest tags are not acceptable.

### Health contract

| Signal | Meaning | Must not imply |
|---|---|---|
| /health/live | API process/event loop is alive | DB, Redis, worker or model is ready |
| /health/ready | Mandatory default dependencies and required schema are ready; PostgreSQL is checked | Optional Redis/Celery or inference is ready |
| /api/models/ready | Selected provider health/readiness | AgentRun worker or Knowledge queue is healthy |
| Worker/queue metrics | Celery worker availability and queue/task state | API readiness or AgentRun worker health |

Keep optional worker health separate from default API readiness. Expose sanitized component status only; never leak secrets, credential-bearing URLs, stack traces or model paths.

### Metrics contract

A3 owns HTTP, AgentRun, queue and worker instrumentation; A2 owns inference metrics; A5 owns Knowledge processing outcomes; A6 owns exporters, scrape configuration and dashboards.

Required low-cardinality metric families:
- HTTP request count and latency histogram by method, normalized route template and status.
- Inference request count, duration, time-to-first-token and failures by mode/backend/outcome/error code.
- AgentRun outcomes, duration, queue age, retries and active worker count.
- Knowledge job outcomes, duration, retries, queue age and parser outcome.
- SQLAlchemy pool checked-out/overflow/wait metrics plus PostgreSQL exporter metrics.
- Redis memory/connected clients, Celery queue depth, active/reserved/scheduled tasks and worker availability.

Never use user/workspace/run/job IDs, prompts, filenames, source text, arbitrary exception strings or full URLs as metric labels. Dashboards must display actual scraped data and show No data when absent; no fabricated sample values. Keep metrics endpoints and exporters internal to the Compose network.

### Logging and traces

Structured logs should include service, environment, request/trace/run/job IDs where available, duration and bounded outcome/error codes. Do not log prompts, uploaded bytes, extracted source text, credentials, cookies, Authorization headers or raw tool output by default. Trace propagation API → outbox dispatcher → Celery task → parser is desirable, but an OTel collector is not a mandatory default service in this cycle.

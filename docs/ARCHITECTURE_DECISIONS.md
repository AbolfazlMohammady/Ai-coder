# Architecture Decision Records

**Status:** Proposed decisions for owner review.  
Format: context → decision → consequences → revisit trigger.

## ADR-001 — Self-hosted inference is the default

**Context:** Product must not require OpenAI, Anthropic, Gemini, OpenRouter or another paid cloud LLM API as its primary intelligence source.

**Decision:** Default deployment targets an operator-controlled local inference endpoint. External providers are optional, disabled by default and explicitly visible. No cloud API key appears in the default environment template.

**Consequences:** We own model download/storage, serving, VRAM operations and model quality validation. Small CPU-capable local profile is required for installation smoke tests. README and config must not imply a hosted provider is mandatory.

**Revisit when:** Product owner explicitly approves an optional hosted integration or hardware constraints require a documented fallback.

## ADR-002 — Modular monolith control plane

**Context:** The repository is a small FastAPI/React application; independent microservices would add deployment and distributed consistency costs before scale is known.

**Decision:** Keep domain modules inside FastAPI with explicit ports/contracts. Run only naturally isolated workloads separately: inference engine, durable worker and sandbox runtime.

**Consequences:** Faster development and simpler local Compose. Module boundaries and internal interfaces must be tested to prevent cross-module coupling.

**Revisit when:** Independent teams, scaling, security isolation or release cadence require service extraction.

## ADR-003 — PostgreSQL is canonical storage

**Context:** Conversation, run, workspace and audit data require transactions, constraints and tenant-scoped queries.

**Decision:** PostgreSQL is system of record. Add Alembic migrations. Redis is ephemeral coordination/queue/stream fanout only. Object storage is for binary artifacts. pgvector is initial retrieval index.

**Consequences:** Data lifecycle and consistency are straightforward. Redis must not be sole storage for agent state. Derived vectors must be rebuildable.

**Revisit when:** Measured retrieval scale justifies Qdrant or another independent vector engine.

## ADR-004 — Durable agent run state and typed events

**Context:** Streaming a model response from an HTTP handler cannot support pause/resume, retries, cancellation or worker recovery.

**Decision:** Every agent task is persisted with explicit state transitions, lease/attempt metadata, checkpoints, tool invocations, approval records and ordered events. Browser streaming is a replayable projection over stored events.

**Consequences:** More schema and worker complexity; enables resumable long tasks and auditable actions. Use outbox/idempotency to protect side effects.

**Revisit when:** A simpler state model demonstrably covers all agent use cases; compare LangGraph against an in-house state machine with failure tests.

## ADR-005 — LangGraph is a candidate, not an architectural dependency

**Context:** LangGraph provides durable execution, graph state, checkpointing and human-in-the-loop capabilities, but AI-Coder needs independent domain contracts and must not be locked to one orchestration library.

**Decision:** Define `AgentOrchestrator` port and evaluate LangGraph adapter against a small persisted state-machine baseline. Adopt only after successful crash recovery, interruption/resume, idempotency and Postgres checkpoint tests.

**Consequences:** Preserves option to use upstream maturity without making graph library types leak into API/database schemas.

**Revisit when:** Evidence shows one approach materially improves correctness or maintainability.

## ADR-006 — Provider-independent typed model interface

**Context:** OpenAI-compatible endpoints are a transport convenience, not a provider abstraction or guarantee of equivalent feature support.

**Decision:** Define a typed adapter contract for text/multimodal parts, tool calls, structured output, streaming, cancellation, usage, health and errors. Implement vLLM, SGLang and llama.cpp adapters behind it.

**Consequences:** Capability negotiation is explicit; conformance tests must cover each engine/model profile. Optional hosted providers can implement the same contract without being default.

**Revisit when:** New serving engine or native protocol provides materially better support.

## ADR-007 — Use official MCP protocol and permission wrapper

**Context:** Proprietary plugin RPC would fragment ecosystem compatibility and make integrations expensive.

**Decision:** Implement official MCP client using maintained SDK, initially stdio and Streamable HTTP. Wrap every discovered tool with AI-Coder schema validation, tenant grants, permissions, approvals, timeout, output limits and audit.

**Consequences:** Broad interoperability with untrusted third-party servers. Protocol support does not imply trust or automatic permission.

**Revisit when:** MCP specification changes or another protocol becomes necessary for a specific integration.

## ADR-008 — Skills are instructions; plugins are integrations

**Context:** Combining instruction packages, executable plugins and agent personas causes unclear trust and lifecycle boundaries.

**Decision:** Skills are versioned declarative SKILL.md packages. Plugins are installable integrations declaring adapters/MCP servers/UI metadata. Agents are configurations of model, instructions and grants. Skill installation does not execute scripts.

**Consequences:** Requires separate registries and permission UX, but makes trust review explicit.

**Revisit when:** Ecosystem requires signed package format or sandboxed executable extension API.

## ADR-009 — Sandboxed code execution is an isolated plane

**Context:** Model-generated shell and repository content are untrusted; API container or host shell access creates catastrophic blast radius.

**Decision:** API/worker cannot execute arbitrary shell. Sandbox supervisor provisions disposable non-root workspaces with scoped mounts, resource limits, no Docker socket, no network by default and audited outputs. Consider microVM/dedicated host for hostile multi-tenant workloads.

**Consequences:** Higher operational cost and latency; prevents normal application compromise from directly becoming host execution.

**Revisit when:** Workload isolation technology changes or multi-tenant threat assessment demands a stronger boundary.

## ADR-010 — pgvector before separate vector service

**Context:** Initial document/memory scale is unknown and relational ACL/source joins are central.

**Decision:** Keep memory/document metadata and vectors in PostgreSQL with pgvector first. Keep an adapter boundary for Qdrant.

**Consequences:** Fewer services and easier transactions. Monitor index size, query latency and ingestion contention.

**Revisit when:** Measured workload exceeds Postgres operational envelope or requires vector-native features.

## ADR-011 — OpenTelemetry is instrumentation contract

**Context:** Product should not depend on one hosted observability vendor.

**Decision:** Emit traces/metrics/logs through OpenTelemetry. Optionally add self-hosted Langfuse for trace UI/evaluation, after telemetry/license settings review.

**Consequences:** Vendor-neutral observability, with operational overhead for storage/retention. Avoid secrets and raw private prompts in metrics/logs by default.

**Revisit when:** An alternate backend offers required capabilities without compromising portability.

## ADR-012 — No claims without verification

**Context:** Product mission depends on trust and agent correctness.

**Decision:** Feature status is one of proposed, in progress, implemented, tested, verified in deployment. Implemented does not mean tested; tested requires named command/results; deployed requires environment evidence.

**Consequences:** Release notes and user-facing UI must distinguish planned, available and experimental capabilities. Benchmarks include reproducible metadata.

**Revisit when:** Status taxonomy needs extension; never weaken evidence requirement.

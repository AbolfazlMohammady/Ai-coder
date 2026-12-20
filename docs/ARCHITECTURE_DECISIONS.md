# Architecture Decision Records

**Status:** Proposed decisions for owner review.  
**Review date:** 2026-12-20  
**Format:** Context → Decision → Consequences → Revisit trigger.

## ADR-001 — Self-hosted inference is the default

Default deployment targets operator-controlled local inference. Hosted adapters are optional, disabled by default, and require explicit configuration and data-routing consent. No external account key appears in the default environment template.

Consequences: model download/storage, serving, VRAM and quality validation are operator responsibilities. Test mocks are not production providers.

## ADR-002 — Modular monolith control plane

Keep domain modules inside FastAPI with explicit ports/contracts. Run naturally isolated workloads separately: inference engine, durable worker and sandbox runtime. Split services only with demonstrated scale, security or release need.

## ADR-003 — PostgreSQL is canonical storage

PostgreSQL owns transactional product data. Redis is ephemeral coordination/queue/stream fanout, not the source of truth. Start retrieval with PostgreSQL/pgvector after the retrieval subsystem exists.

## ADR-004 — Durable agent state and typed events

Every agent task is persisted with explicit transitions, lease/attempt metadata, checkpoints, tool invocations, approval records and ordered events. Browser streaming is a replayable projection over stored events. Use outbox/idempotency to protect side effects.

## ADR-005 — LangGraph is a candidate, not an architectural dependency

Define an `AgentOrchestrator` port and compare LangGraph with a small persisted state machine. Adopt only after crash recovery, interruption/resume, idempotency and PostgreSQL checkpoint tests.

## ADR-006 — Provider-independent typed model interface

Define a typed adapter contract for text/multimodal parts, tool calls, structured output, streaming, cancellation, usage, health and errors. Implement vLLM, SGLang and llama.cpp adapters behind it. OpenAI-compatible HTTP is transport compatibility only.

## ADR-007 — Official MCP protocol with permission wrapper

Use maintained MCP SDK, initially stdio and Streamable HTTP. Wrap discovered tools with schema validation, tenant grants, permissions, approvals, timeout, output limits and audit. Connectivity does not imply server trust.

## ADR-008 — Skills differ from plugins

Skills are versioned declarative SKILL.md packages. Plugins are installable integrations declaring adapters/MCP servers/UI metadata. Agents are configurations of model, instructions and grants. Skill installation does not execute scripts.

## ADR-009 — Sandboxed code execution is an isolated plane

API/worker cannot execute arbitrary shell. Sandbox provisions disposable non-root workspaces with scoped mounts, resource limits, no Docker socket, no network by default and audited outputs. Consider microVM/dedicated host for hostile workloads.

## ADR-010 — pgvector before separate vector service

Keep memory/document metadata and vectors in PostgreSQL initially. Keep adapter boundary for Qdrant; revisit only when measured query/scale requirements justify it.

## ADR-011 — OpenTelemetry is instrumentation contract

Use vendor-neutral OpenTelemetry APIs for traces/metrics/logs. Optional dashboards or hosted products must not become required for core operation.

## ADR-012 — Public deployment blocked by security gates

No public multi-user deployment before authentication, workspace ownership, scoped query enforcement, migration lifecycle, rate limits and cross-tenant tests. No coding tool before sandbox policy and boundary tests.

## Open decisions

- Choose hand-built persisted state machine vs LangGraph after recovery tests.
- Choose Celery vs Dramatiq/another worker after execution-lifecycle spike.
- Select exact embedding/reranker revisions after multilingual retrieval evaluation.
- Select production sandbox boundary after threat model and escape testing.

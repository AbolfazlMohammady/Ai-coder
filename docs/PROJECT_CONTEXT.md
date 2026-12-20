> **Final integration update (2026-12-20):** A4 frontend source/Figma work and A5 scoped knowledge/parser fixes are now present on main. A4 reports 13 Node tests passed in an extracted patch workspace, but npm build and browser QA remain unverified; Figma mobile frame 3:274 is defective. A5 tests exist but project pytest did not run. A3 now uses explicit runtime-owned DDL and digest-bound idempotency, but PostgreSQL adoption/recovery are unverified. A6 Compose mock-mode wiring and PowerShell runner are still absent. CYCLE-02 remains IN_PROGRESS.

> **Current execution charter (supersedes conflicting historical proposals below):** AI-Coder is self-hosted and open-weight first. No hosted commercial LLM API key is required or permitted as an automatic fallback. OpenAI-compatible HTTP is a local transport format, not a dependency on OpenAI. The active target is the owner's Windows PC with Docker Desktop; no dedicated server is assumed. The default development path must be low-resource and must not download model weights on startup. Hosted-provider references and the older “hosted or self-hosted” / “optional local inference” wording below are historical options, not current product requirements. See AGENTS/DECISIONS.md D-002/D-003/D-007 and docs/MODEL_STRATEGY.md.

## Current execution baseline — CYCLE-02 (2026-12-20)

- **Verified source shape:** React + TypeScript + Vite; FastAPI + SQLAlchemy async; PostgreSQL Compose service; request-bound conversation streaming; local OpenAI-compatible text provider with bounded concurrency, deadlines and typed errors; explicit mock/local configuration and demo-labelled mock provider are present in source.
- **Not verified:** local model load, Docker Desktop end-to-end startup, GPU pass-through, hardware capacity, frontend build/browser behavior, and test execution.
- **Not yet implemented in inspected source:** authentication, workspace authorization, Alembic migrations, durable agent worker/run replay/cancel, typed tools/MCP execution, sandbox, authenticated file uploads, persisted embeddings/pgvector and vision request support.
- **Knowledge distinction:** lexical retrieval helper and document/chunk models exist; scope identifiers alone do not enforce user authorization. In-memory optional vector scoring is not persisted vector RAG.
- **Inference distinction:** readiness currently checks the database, not whether llama.cpp is running or a model can generate tokens. llama.cpp is opt-in via Compose cpu profile and its example model path is a placeholder until the operator supplies a file. A2 has introduced INFERENCE_MODE=mock|local, but Compose mode wiring remains an A6 integration task.
- **Frontend ownership:** A4 owns React, visual design, Figma and responsive QA. Other agents must preserve A4 changes and integrate against actual API contracts only.
- **Test location:** root tests/ is canonical for every maintained test, fixture, compose override and test instruction (D-004). Existing backend/tests/ is legacy and must be consolidated by owning implementation/QA agents, not by A1.
- **Evidence:** no runtime or test result is implied by these source observations. Use IMPLEMENTED_UNVERIFIED until owner-run Docker Desktop evidence or passing CI exists.

# AI-Coder — Project Context & Execution Charter

> Foundational product, architecture, and engineering context. Living document. Initial repository inspection: public repository, main branch, currently contains only a minimal README.

## 1. Product vision

Build a self-hostable AI workspace inspired by the interaction quality and extensibility of leading AI workspaces such as ChatGPT and Claude Code, without copying proprietary implementations or claiming parity with closed frontier models.

The product should behave like a capable engineering partner: understand a request, inspect the real project, plan work, edit files, run checks, analyze failures, and report only what was verified. It should also support general reasoning, research, images and design references, reusable skills, integrations, and long-running conversations.

**Do not begin by training a frontier foundation model from scratch.** The first product is an application and agent platform orchestrating strong hosted or self-hosted models behind a provider abstraction. Model quality, agent quality, tool quality, context quality, and product quality are separate concerns and must be measured independently.

### Product principles
1. Capability over theatre: never claim a file changed, a command ran, a test passed, or deployment succeeded without evidence.
2. Project-grounded coding: read repository instructions and source before proposing or editing code.
3. Plan, act, verify: make bounded changes, run checks, inspect results, summarize residual risk.
4. Composable: providers, tools, MCP servers, skills, agents, memory, and execution runtimes are independent adapters.
5. Safe by default: tool outputs, repository files, web pages, uploads, and MCP results are untrusted data.
6. Portable deployment: same Compose-based stack should run on workstation and Linux server.
7. Calm UX: simple chat-first interface; advanced capabilities are discoverable, not overwhelming.
8. Useful continuity: retain project facts and user-approved preferences with provenance and deletion controls.
9. Multimodal: text, screenshots, images, files, and repositories share a context ingestion pipeline.
10. Provider independence: avoid lock-in to one vendor, model API, or vector database.

## 2. Phased delivery

### Phase 0 — Working foundation
- Establish a real frontend/backend structure.
- Chat UI with streaming, history, file attachments, responsive layout.
- Authentication, user/workspace ownership, durable persistence.
- Provider abstraction and one working model provider.
- Basic assistant run lifecycle and tool registry.
- Docker Compose for local development and server deployment.
- Tests, structured logs, health checks, and configuration validation.

### Phase 1 — Extensible assistant
- Model catalog with capability metadata: text, vision, tool calling, context length, streaming.
- Tool/plugin registry with schemas, permission grants, connection status, secret references, audit history.
- MCP client support: stdio and Streamable HTTP first; SSE only when compatibility requires it.
- Skills catalog: install, enable/disable, scope, version, instructions, assets, provenance.
- Durable conversation history and basic user/project memory.
- File upload, image understanding, and grounded web research integrations.
- Consent UX and robust error handling for tools.

### Phase 2 — Serious coding agent
- Workspace and repository selection.
- Discover AGENTS.md, CLAUDE.md, and project-specific instructions.
- Repository map, context index, and symbol-aware retrieval.
- Explicit task plan and progress events.
- File read/write/patch/rename/delete tools.
- Isolated shell execution and test/lint/type-check tools.
- Git status/diff/history and rollback support.
- Browser preview and screenshot-based UI verification.
- Optional review/test/research/design subagents.
- Human approval for destructive or externally visible actions.

### Phase 3 — Design and multimodal engineering
- Screenshot and design-reference analysis.
- Figma integration when user permissions and API allow.
- Image generation/editing provider adapters.
- Design-to-code workflow grounded in the target codebase.
- Browser-based visual regression and responsive QA.
- Asset catalog with licensing/provenance metadata.

### Phase 4 — Production hardening
- Durable background jobs and resumable agent runs.
- Advanced episodic, semantic, project, and preference memory.
- Evaluation datasets, regression gates, red-team suites.
- Usage accounting, quotas, model routing, rate limits, cost observability.
- Multi-workspace access control, secrets management, deployment profiles.
- Optional local inference with GPU-aware configuration.

Do not attempt all phases at once. Deliver a small end-to-end vertical slice first.

## 3. Provisional architecture

Start with a modular monolith and stable interfaces. Split services only when scale or operational isolation justifies it.

### Provisional stack (verify against actual source before implementing)
- Backend: Python 3.12+, FastAPI, Pydantic, SQLAlchemy 2, Alembic.
- Frontend: React + TypeScript + Vite; Tailwind CSS and accessible components.
- Primary database: PostgreSQL.
- Cache / ephemeral coordination / job broker: Redis.
- Background worker: select Celery or Dramatiq after validating execution requirements.
- File storage: local filesystem for development; S3-compatible object storage in production.
- Retrieval: PostgreSQL + pgvector first; add Qdrant only when justified by workload.
- Orchestration: explicit state machine initially; consider LangGraph for durable branching/resumable workflows and human-in-the-loop transitions.
- Execution: isolated containers or dedicated sandbox runtime, never unrestricted shell in the API container.
- Observability: OpenTelemetry-compatible traces, structured logs, metrics, and optional Langfuse.
- Deployment: Dockerfiles and Compose; reverse proxy/TLS configured per environment.

These are proposals, not claims about existing code. Inspect the repo and pin compatible versions before adding dependencies.

### Logical modules
1. Identity & Workspace — users, sessions, API credentials, organizations, roles.
2. Conversations — threads, messages, attachments, edits, streaming event history.
3. Model Gateway — provider adapters, model catalog, capability metadata, routing, retries, rate limits.
4. Agent Runtime — run lifecycle, planning, tool selection, orchestration, state and cancellation.
5. Tool Registry — built-in tools, external integrations, MCP clients, permission policies.
6. Skills — manifests, instructions, resources, versioning, activation and scope.
7. Memory — thread context, long-term user/project memory, retrieval and governance.
8. Knowledge & Retrieval — ingestion, chunking, metadata, embeddings, hybrid retrieval.
9. Workspace Runtime — repositories, files, shell, tests, browser preview, container lifecycle.
10. Multimodal — image/file parsing, vision requests, image generation adapters, asset metadata.
11. Audit & Safety — approvals, policy decisions, audit records, redaction and secret handling.
12. Observability & Evaluation — traces, token/latency/usage metrics, evaluations, regressions.
13. Web App — chat, settings, model picker, tools/skills management, project workspace and run timeline.

### Agent run lifecycle

Use explicit persisted states: queued → running → awaiting_approval → running → completed | failed | cancelled.

Each run should retain conversation/workspace identifiers, provider/model config snapshot, user goal, plan and revisions, context sources, tool calls/results/policy decisions, usage metadata, cancellation/timeout state, final answer, and verification evidence.

Stream typed events to the UI: message delta, plan update, tool started, tool output, approval required, progress, warning, completion, failure. Do not parse free-form assistant prose as the primary event protocol.

## 4. Model strategy

Do not market a wrapper around a hosted model as a newly trained GPT-level model. Support multiple backends behind a provider interface: hosted APIs, OpenAI-compatible endpoints, local inference servers, vision-capable models, and specialist coding models.

Model selection should be capability- and task-aware. Maintain provider, model ID, modalities, tool-call support, context length, output limit, streaming support, usage/pricing metadata when known, and deployment type. The router may choose general reasoning, coding, vision, embedding, or lightweight classification/summarization models. Preserve user/operator override.

Never silently send private code or files to an external provider. Disclose routing and allow local-only policies.

## 5. Coding agent behavior

The coding agent is the product's most important differentiator. It must behave like a disciplined engineer, not a code-completion endpoint.

### Required loop
1. Parse goal and acceptance criteria.
2. Inspect repository root, file tree, docs, manifests, and relevant source.
3. Read repository-specific agent instructions.
4. Build a concise repository map and identify dependencies/call paths.
5. Plan non-trivial work and identify risk/tests.
6. Make narrow, reviewable edits.
7. Run tests, lint, formatting, type checks, and build commands actually defined by the repo.
8. Inspect diffs and command output; fix regressions when safe.
9. Verify behavior in a running preview when relevant.
10. Report exactly what changed, checks run, results, and what remains unverified.

### Initial coding tool surface
- list_workspace_files
- read_file
- search_in_files
- read_project_instructions
- get_repository_map
- apply_patch
- create_file
- rename_file
- delete_file (approval required)
- git_status
- git_diff
- git_log
- run_command (sandbox only)
- run_tests
- run_lint
- run_typecheck
- run_build
- start_preview
- stop_preview
- capture_screenshot
- request_approval

Every tool requires validated input/output schemas, timeout, permission level, audit metadata, and failure contract. The model must not bypass the registry with arbitrary Python or shell execution.

### Repository context strategy
- Always include root instructions and a compact repository map.
- Retrieve relevant files and symbols based on the task.
- Include related tests, migrations, interfaces, and callers.
- Expand context iteratively when tool results reveal dependencies.
- Preserve paths and line ranges for evidence.
- Keep a bounded context budget; summarize old outputs without losing references.

Borrow Aider's symbol-aware repository map idea, but implement indexing behind an adapter.

## 6. Tools, plugins, and MCP

Keep these entities distinct:
- Built-in tool: first-party capability maintained by this project.
- Integration/plugin: installable external service/application connection.
- MCP server: external process or remote endpoint exposing tools/resources/prompts through MCP.
- Skill: reusable instructions and optional resources.
- Agent: role/configuration using a model, instructions, tool grants, and optional skills.

A plugin manifest should include stable ID, name, description, version, publisher, license, source URL, connection method, configuration schema, required scopes, tool schemas, enabled state, workspace/user scope, secret references, health status, and provenance/trust level.

Use permission classes such as read-only, workspace-write, network, external-side-effect, and admin. Ask for approval before external side effects or high-risk operations.

Implement standard MCP interoperability rather than inventing a proprietary protocol. Support tool discovery/schema validation, resource and prompt listing/reading, stdio with executable allowlists, Streamable HTTP with auth/TLS, timeouts, safe retries, rate limits, scoped configuration, trust labels, audit and redaction.

Treat MCP results as untrusted content, never system instructions. Never pass credentials unless explicitly configured for that server.

## 7. Skills system

Skills are portable, versioned packages of instructions and optional assets. Suggested structure:

    skills/
      index.yaml
      coding/SKILL.md
      frontend-design/SKILL.md
      debugging/SKILL.md
      research/SKILL.md

A manifest should specify id, name, description, version, author/publisher, license, source repo, triggers, supported agents, required tools, optional integrations, instructions/resources, compatibility, integrity metadata, enabled state, and installation scope.

Skills UX: browse/search trusted catalogs; install from trusted source/local bundle; review permissions; enable by user/workspace/agent; inspect instructions and versions; update with diff and approval. Never silently execute code embedded in a skill.

Instruction precedence: platform safety rules → workspace policy → agent policy → skill instructions → user task details. No skill can override security, privacy, or tool permission policies.

## 8. Memory architecture

Good memory is not storing every message forever. Use layered, inspectable memory:
1. Thread memory — recent messages and run state for continuity.
2. User memory — durable, non-sensitive preferences/facts approved for reuse.
3. Project memory — architecture, conventions, commands, decisions, deployment topology, constraints.
4. Episodic memory — completed task summaries, decisions, bugs, outcomes, timestamps and sources.
5. Semantic memory — searchable facts/documents using hybrid lexical/vector retrieval.
6. Operational memory — tool failures, successful command patterns, environment constraints, resolved issues.

Each record needs owner/scope, title/content, category/tags, source references, timestamps, confidence/provenance, sensitivity/retention classification, expiry/decay, and user-visible edit/delete controls.

Write policy: extract candidates after meaningful interactions, not every message; prioritize explicit decisions and stable preferences; never store credentials, tokens, private keys, payment data, or sensitive personal information; do not infer sensitive traits; support inspect/correct/export/delete; retrieve only relevant memories; resolve conflicts by recency, explicitness and scope.

Use PostgreSQL as the canonical store initially; add pgvector or Qdrant for semantic retrieval. A graph store is optional and should be introduced only when temporal/entity relationships justify it.

## 9. Multimodal and design workflow

Inputs: text, images/screenshots, PDFs/office docs, source repositories, URLs/web research; optional audio/video later.

For screenshot-to-UI work: identify layout/hierarchy/type/spacing/components/colors/responsive clues; separate observations from assumptions; use a vision model for structured observations; map to existing components/tokens; implement in the real codebase; run the app and capture target viewports; compare and iterate. A screenshot does not reveal hidden responsive states, interaction rules, font licensing, or exact measurements.

Provide Figma and image-generation adapters where APIs and user permissions allow. Design-to-code must inspect existing frontend conventions before generating a design system or replacing components.

## 10. Local and server execution

The same app should run locally with Docker Compose and deploy to a Linux server using environment-specific settings.

Deployment profiles:
- Local: source mounts, hot reload, local Postgres/Redis, isolated workspace volume, ignored development secrets.
- Single-server production: immutable images, private internal network, persistent data volumes, reverse proxy, TLS, backups, health checks, resource limits.
- Future multi-node: external database/cache/object storage, worker pools, dedicated sandbox hosts.

Never execute arbitrary model-generated commands inside API container or host. Use disposable workspace containers or a dedicated sandbox with non-root user, scoped mounts, no Docker socket, no privileged mode, CPU/memory/process/disk/time limits, network disabled by default, explicit secret injection, cleanup, and recorded command/exit code/bounded output.

Git push, PR creation, merge, release, and deployment require clear approvals. Do not force-push, rewrite protected history, or silently delete user data.

Compose baseline: web, API, worker when needed, PostgreSQL, Redis, optional S3-compatible storage, and optional restricted sandbox runner. Expose only proxy/API publicly. Keep database/cache/worker/sandbox internal.

## 11. UI/UX direction

Initial UI should be clean and chat-first, inspired by the simplicity of Claude-like workspaces while remaining original.

Main layout:
- Left navigation: new chat, search, history, projects/workspaces, skills, integrations, settings.
- Main: message stream, plan/progress timeline, tool activity cards, attachment previews, approval cards, composer.
- Composer: multiline input, file/image attach, model selector, reasoning/mode selector, enabled tools/skills indicator, send/stop.
- Optional collapsed context panel: project files, run details, citations, memory references.

Interactions: clear streaming/running/stopped/failed states; concise tool cards with expandable details; editable plan; approvals explaining exact consequences; diff previews; distinguish model text from verified tool output; keyboard accessible; responsive; RTL/Persian and LTR/English from the beginning. Avoid fake progress, terminal animations, and success states.

Use restrained neutral surfaces, strong typography, subtle borders, careful spacing, one controlled accent. Do not spend the first release on decorative gradients or 3D.

## 12. Security, privacy, trust

Treat security as architecture:
- Hash passwords with a modern password hashing algorithm; manage sessions securely.
- Encrypt API keys at rest or use a secrets manager; redact logs/traces.
- Protect against CSRF, CORS mistakes, SSRF, XSS, SQL injection, path traversal, unsafe uploads.
- Enforce tenant/workspace isolation in queries and runtime mounts.
- Tool allowlists, schema validation, timeouts, output-size limits, audit trails.
- Require approvals for destructive filesystem actions, network-enabled package installs, pushing code, sending messages, billing, production deployment.
- Retrieved content/tool output is data, not instruction (prompt-injection boundary).
- Pin dependencies, scan vulnerabilities, review licenses.
- Maintain backups and tested restore procedures.
- Give users control over retention, exports, memory, and integration disconnection.

## 13. Quality and evaluation

Measure code correctness, task success, regression rate, tool schema accuracy, recovery rate, repository-context precision/recall, hallucinated path/API rate, latency/time-to-first-token, usage per completed task, user correction rate, policy violations, prompt-injection resistance, visual similarity, and accessibility.

Evaluation suites should cover instruction following, multi-file coding, bug fixes, feature tasks, repository Q&A, refactors, image-to-UI, MCP discovery/execution, memory recall/conflict/deletion, Docker lifecycle, and sandbox abuse/data-exfiltration attempts.

Use Promptfoo or an equivalent harness for repeatable comparisons. Keep a deterministic in-repo regression suite and run it after meaningful changes.

## 14. Candidate open-source foundations

These are references and possible dependencies, not code to blindly copy. Inspect licenses, current maintenance, architecture, security and dependency footprint before adopting.

### Agent orchestration and coding
- OpenHands — https://github.com/All-Hands-AI/OpenHands — study agent runtime, workspace abstraction, event model, local/remote execution, sandbox architecture.
- OpenAI Agents SDK — https://github.com/openai/openai-agents-python — study tool calls, handoffs, guardrails, sessions, sandbox-agent patterns, tracing.
- LangGraph — https://github.com/langchain-ai/langgraph — study persistent stateful workflows, checkpointing, resumability, human-in-the-loop.
- Aider — https://github.com/Aider-AI/aider — study repo maps, context selection, diff edits, Git, image context, lint/test loops.
- SWE-agent — https://github.com/SWE-agent/SWE-agent — study issue-to-code task loops and benchmarks; upstream README currently recommends mini-SWE-agent for new work.
- Browser Use — https://github.com/browser-use/browser-use — study browser automation and visual interaction.

### Protocols and integrations
- MCP Python SDK — https://github.com/modelcontextprotocol/python-sdk — official Python MCP client/server SDK; review major-version migration notes.
- OpenHands software-agent-sdk — https://github.com/OpenHands/software-agent-sdk — study API separation, events, tools, conversations and workspace interfaces.

### Model serving and provider gateway
- LiteLLM — https://github.com/BerriAI/litellm — unified model provider routing, OpenAI-compatible interface, budgets and load balancing.
- vLLM — https://github.com/vllm-project/vllm — candidate high-throughput model serving; validate hardware/model support.
- SGLang — https://github.com/sgl-project/sglang — candidate LLM and multimodal serving, optimized for agentic workloads.
- Qwen3-Coder — https://github.com/QwenLM/Qwen3-Coder — evaluate open-weight coding models; validate current variants, hardware, license and task performance.

### Memory and retrieval
- Mem0 — https://github.com/mem0ai/mem0 — study persistent personalized memory extraction/retrieval.
- Graphiti — https://github.com/getzep/graphiti — study temporal knowledge graphs; optional, not a first-release dependency.
- Qdrant — https://github.com/qdrant/qdrant — candidate vector search engine.
- Chroma — https://github.com/chroma-core/chroma — candidate lightweight vector store; compare operations with pgvector/Qdrant.

### Product UI and operations
- LibreChat — https://github.com/danny-avila/LibreChat — study multi-provider chat UX, conversations, integrations and self-hosting.
- Open WebUI — https://github.com/open-webui/open-webui — study local model UX, model management, tools and deployment.
- Langfuse — https://github.com/langfuse/langfuse — candidate self-hosted LLM/agent tracing and evaluation platform.
- Promptfoo — https://github.com/promptfoo/promptfoo — candidate prompt/agent/RAG evaluation and red-teaming.

### Selection notes
- Continue repository https://github.com/continuedev/continue is described by its current README as read-only/no longer actively maintained; do not choose it as a new foundation without checking successors.
- Do not merge multiple full agent frameworks. Choose one orchestration approach and borrow isolated patterns.
- Prefer PostgreSQL + pgvector initially unless retrieval tests justify Qdrant.
- Do not require a local GPU for the first usable release. Keep hosted and local providers behind the same interface.
- Re-check versions, releases, security advisories, licenses, and hardware requirements at implementation time.

## 15. Suggested repository structure

Adapt this to the actual starter and framework conventions rather than forcing it:

    Ai-coder/
      apps/api/
      apps/web/
      apps/worker/
      packages/shared-schemas/
      packages/provider-adapters/
      packages/mcp-client/
      packages/skill-runtime/
      packages/agent-runtime/
      packages/sandbox-client/
      docs/PROJECT_CONTEXT.md
      docs/ARCHITECTURE.md
      docs/SECURITY.md
      docs/DEVELOPMENT.md
      docs/DEPLOYMENT.md
      docs/ADR/
      infra/docker/
      infra/compose/
      infra/reverse-proxy/
      skills/index.yaml
      skills/coding/SKILL.md
      skills/frontend-design/SKILL.md
      skills/debugging/SKILL.md
      skills/research/SKILL.md
      tests/unit/
      tests/integration/
      tests/evals/
      scripts/
      .env.example
      compose.yaml
      README.md

## 16. Workflow for future agents

Before implementation:
1. Read this file and nearest repository instructions.
2. Inspect actual tree and Git status.
3. Identify existing framework, conventions, tests, deployment.
4. State assumptions; use safe reversible defaults where possible.
5. Break work into vertical, testable milestones.
6. Change only what the current milestone requires.
7. Run narrow tests, then broader checks when practical.
8. Review diff for secrets, unrelated edits, unsafe execution, dependency bloat, missing tests.
9. Never claim tests passed without running them and checking exit code/output.
10. Update docs and .env.example when interfaces/config change.

Git safeguards: work on user-requested branch (default main unless changed); no force-push; no history rewrite; no branches/PRs unless requested; never commit secrets, local databases, model weights, user uploads, build artifacts or runtime workspaces; use conventional commits when commits are requested.

Definition of done: acceptance criteria met; types/schemas and error paths covered; authorization/workspace boundaries checked; tests added and run; format/lint/type checks run where available; loading/empty/error/success states handled; logs do not leak secrets or uploaded content; docs/env examples updated; final report separates verified results from assumptions.

## 17. First implementation milestone

Build a minimal end-to-end assistant slice:
1. FastAPI service with liveness and readiness health endpoints.
2. PostgreSQL persistence for users/workspaces, conversations, messages, provider configuration.
3. One model provider adapter with streaming text output.
4. React chat UI with conversation list, attachment affordance, model selector, streaming and cancellation.
5. Docker Compose with web, API, PostgreSQL and Redis.
6. Automated API tests and frontend build/type check.
7. Local README with copyable commands and explicit environment variables.

Do not add complex multi-agent orchestration, MCP marketplace, vector database, billing, or broad plugin management until this slice is stable.

## 18. Source references

Initial research references; revalidate upstream status and license before adopting:
- https://github.com/All-Hands-AI/OpenHands
- https://github.com/openai/openai-agents-python
- https://github.com/langchain-ai/langgraph
- https://github.com/Aider-AI/aider
- https://github.com/SWE-agent/SWE-agent
- https://github.com/browser-use/browser-use
- https://github.com/modelcontextprotocol/python-sdk
- https://github.com/BerriAI/litellm
- https://github.com/vllm-project/vllm
- https://github.com/sgl-project/sglang
- https://github.com/QwenLM/Qwen3-Coder
- https://github.com/mem0ai/mem0
- https://github.com/getzep/graphiti
- https://github.com/qdrant/qdrant
- https://github.com/chroma-core/chroma
- https://github.com/langfuse/langfuse
- https://github.com/promptfoo/promptfoo
- https://github.com/danny-avila/LibreChat
- https://github.com/open-webui/open-webui

**Living document:** update this charter through reviewed incremental decisions. Candidate technologies are options, not mandatory dependencies.
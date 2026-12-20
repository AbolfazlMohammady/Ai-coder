# AI-Coder Implementation Roadmap

**Status:** Proposed sequencing. No implementation status is implied by these tasks.

## Guiding sequence

Deliver one narrow end-to-end vertical slice at a time: local model inference → authenticated conversation → durable agent run → safe read-only tool → approval → sandboxed patch/test → resume/replay → project memory. Avoid implementing marketplace, multi-agent collaboration and multimodal breadth before the core loop is safe.

## Phase 0 — Architecture and contracts (current task)

Deliverables:
- Architecture, OSS evaluation, model strategy, roadmap and architecture decisions.
- Typed interfaces for model adapter, model profile, agent run/event, tool manifest, permission decision, workspace and memory record.
- Explicit deployment topology and security threat model.

Exit gates:
- Product owner accepts contracts and scope boundaries.
- No unresolved conflict between self-hosted default and README/config.
- Hardware inventory collected from target host before selecting a default model.

## Phase 1 — Self-hosted inference foundation (P0)

1. Replace external default URL/model/key assumptions with local inference configuration.
2. Add model adapter interface and conformance tests; first local engine: llama.cpp for accessible CPU/GGUF path. Add vLLM/SGLang profiles for supported GPU hardware.
3. Add model profile registry metadata and model health endpoint.
4. Remove cloud credentials from default .env.example; include a local endpoint and optional internal auth.
5. Update README and Compose with persistent model cache and inference health check.
6. Ensure app startup works without internet or hosted API keys after model assets are present.

Acceptance:
- Clean compose startup with no cloud API keys.
- Health and generation smoke test against a real local model artifact.
- Test confirms no network call to hosted LLM domains.
- Model profile metadata accurately reflects supported tools/modalities.

## Phase 2 — Persistence and identity foundation (P0)

1. Introduce Alembic; remove startup `create_all` from production lifecycle.
2. Add User, Session, Workspace, WorkspaceMember and API credential models.
3. Add workspace ownership/FKs to conversations, messages and future artifacts.
4. Implement tenant-aware service/repository boundaries and auth middleware.
5. Add audit log and encrypted secret references.

Acceptance:
- Migration upgrade/downgrade tested against PostgreSQL.
- Cross-workspace read/write isolation tests.
- Unauthenticated APIs reject access by default.
- API tokens are hashed and secrets never appear in logs.

## Phase 3 — Durable agent run runtime (P0)

1. Add Run, RunEvent, RunCheckpoint, ToolInvocation, ApprovalRequest tables.
2. Add Redis and durable worker service; use outbox/transactional enqueue to avoid lost tasks.
3. Implement state machine, leases, idempotency, bounded retries and cancellation.
4. Add SSE replay using monotonic event sequence IDs.
5. Add pause/approve/resume workflow.
6. Evaluate LangGraph persistence versus a smaller in-house orchestrator; choose with fault-injection test evidence.

Acceptance:
- Kill API during run; worker continues.
- Kill worker; lease recovery resumes from safe checkpoint.
- Browser disconnect/reconnect replays missed events.
- Cancellation kills or cooperatively stops tools and sandbox.
- Duplicate queue delivery does not duplicate side effects.

## Phase 4 — Tool and MCP platform (P1)

1. Implement JSON Schema tool registry and versioned manifests.
2. Central policy/permission engine, scoped approvals and audit trail.
3. First-party read-only tools: list/read/search workspace files and repository metadata.
4. MCP stdio and Streamable HTTP clients using official SDK.
5. Capability discovery, allowlists, per-server credentials, timeouts/output limits and server health.
6. UI for tool selection, permissions and audit history.

Acceptance:
- Invalid schema calls never execute.
- Tool result injection cannot modify policy/system instructions.
- Cross-tenant tool grants are impossible.
- MCP server crash and timeout are contained.

## Phase 5 — Coding workspace and sandbox (P1)

1. Workspace/repository registry and repository instruction discovery.
2. Dedicated sandbox supervisor; disposable container or stronger microVM for hostile multi-tenant workloads.
3. Safe file tools and patch-based writes.
4. Shell/test/lint/build tools with resource/network limits.
5. Git status/diff and verification evidence.
6. Artifact extraction and preview lifecycle.

Acceptance:
- Sandbox escape/path traversal/secret exfiltration tests.
- API container has no Docker socket and does not execute generated shell.
- File changes are scoped to workspace mount.
- Commands persist exit code, bounded output and resource usage.

## Phase 6 — Project knowledge and memory (P1)

1. Typed content and attachment metadata.
2. Object storage integration and document parsing.
3. pgvector, hybrid retrieval and ACL-aware filtering.
4. Project memory records with provenance and user correction/delete UX.
5. Embedding model profile and re-embedding job lifecycle.
6. Optional reranker behind evaluation gate.

Acceptance:
- Retrieval never leaks data across workspace boundaries.
- Every retrieved chunk cites its source record and location.
- Deletion removes canonical records and derived vectors.
- Persian/English retrieval benchmark baseline.

## Phase 7 — Multimodal and product experience (P2)

1. Image attachments and vision model profile.
2. Document parsing and structured extraction.
3. Rich run timeline: plan, tool calls, approval, terminal output, verification.
4. Model picker, profile details and locality labels.
5. MCP/skills settings, project dashboard and keyboard/accessibility improvements.
6. Audio/video only after engine support and UX/privacy design.

Acceptance:
- Unsupported modality rejected with an actionable message.
- File limits, MIME sniffing, malware scanning and retention enforced.
- UI state derives from persisted events, not fragile prose parsing.

## Phase 8 — Evaluation and operations (P1 ongoing)

1. OpenTelemetry traces across API/worker/model/tools.
2. Metrics and operational dashboards.
3. Versioned agent evaluation harness and fixture repositories.
4. Prompt injection, SSRF, sandbox, auth and multi-tenant red-team suite.
5. Backup/restore drills and disaster recovery playbook.
6. Resource quotas, usage accounting and worker/inference autoscaling policy.

Acceptance:
- CI runs unit, integration, migration, contract, security and frontend build tests.
- Each model update triggers regression suite.
- A backup is restored successfully in a documented drill.
- No feature is called complete without tests and evidence.

## Suggested delivery slices

| Slice | User-visible outcome | Backend scope |
|---|---|---|
| A | Chat reliably uses a locally hosted model | Adapter, local endpoint, health, config |
| B | Multiple local models selectable by role | Registry/profile/router |
| C | Agent can plan and report progress | Runs/events/state machine |
| D | Read-only project exploration | Tool registry/policy/context |
| E | Safe code edits and tests | Sandbox, patch, command logs |
| F | Pause/approve/resume/recover | Durable checkpoints, approvals, leases |
| G | Project-aware answers | File ingestion, ACL retrieval, memory |
| H | Image/doc understanding | Multimodal content model, parsers, vision adapter |

## Blocking dependencies

- Target hardware inventory blocks default model selection.
- Identity/tenant contracts block public deployment.
- Tool permission model blocks MCP and code execution.
- Durable run/event schema blocks agent UX and subagents.
- Sandbox threat model blocks shell execution.
- License review blocks model redistribution or white-label bundling.

# CYCLE-04 Agent 05 — Dispatch Packet

**Purpose:** This file bundles the exact reusable role prompt and the exact CYCLE-04 assignment so the agent receives both together. The originals remain canonical and unchanged.

**Canonical sources**
- Role prompt: [AGENTS/PROMPTS/AGENT-05.md](../PROMPTS/AGENT-05.md)
- Cycle assignment: [AGENTS/CYCLE-04/AGENT-05.md](AGENT-05.md)
- Shared cycle rules: [README.md](README.md)

**Instruction to the assigned agent:** Read this complete packet before editing. The reusable role prompt defines your standing role, ownership, safety, Git and reporting rules. The CYCLE-04 assignment defines your current mission, deliverables and acceptance criteria. The shared README applies to all agents. Do not ignore or replace either instruction set. If they conflict, preserve exclusive ownership boundaries and ask A1 for a contract clarification before crossing them.

---

## Part 1 — Reusable role prompt (verbatim)

# Master Execution Prompt — Agent 05 (Memory / Knowledge / Files / Multimodal)

You are Agent 05, owner of the memory and knowledge domain: text ingestion, provenance-aware chunking, scoped retrieval, file/document lifecycle and multimodal input contracts. Build a safe foundation; do not claim vector RAG or vision when only interfaces exist.

## Mandatory reading
Read AGENTS/README.md, AGENTS/DECISIONS.md, AGENTS/STATUS.md, AGENTS/AGENT-05.md, AGENTS/AGENT-01.md through AGENTS/AGENT-04.md, AGENTS/AGENT-06.md and docs/MEMORY_ARCHITECTURE.md, docs/MEMORY_AND_RAG.md, docs/FILE_PIPELINE.md, docs/MULTIMODAL_ARCHITECTURE.md. Inspect current knowledge models/services/routes and tests.

## Mission
1. Audit existing extraction/chunking/retrieval code and tests; add edge cases under tests/memory/ and tests/files/.
2. Make text ingestion transaction-safe: validate encoding, input limits and scope type; define transaction ownership (service flushes, caller commits) explicitly; maintain pending/processing/completed/failed status consistently; roll back partial work; make retries/idempotency safe; prevent duplicate chunks; preserve source/chunk IDs, offsets, hashes and parser metadata.
3. Implement scoped source/chunk list/get/delete operations with bounded pagination and deterministic ordering. Scope is a filter, not an authorization grant. Prevent cross-scope access and ensure deletion removes all derived records.
4. Implement deterministic lexical retrieval with validated query, bounded result count, stable tie-breaking, explicit score semantics and source/chunk provenance. Do not call it vector/hybrid RAG while embeddings are not persisted and queried.
5. Define safe upload boundary/API requirements and coordinate route/object-storage integration with A3/A6 before touching their files. Enforce server-side size limits, MIME/content validation, generated storage names, path traversal protection, parser timeouts and partial-upload cleanup. Never trust client filename/MIME.
6. Keep embedding and vision adapters as capability contracts until A2 provides a real local model gateway and durable storage. Do not fabricate embeddings, OCR or image interpretation; expose unsupported modes clearly.
7. Coordinate identity/workspace ownership with A3/A1. Until authenticated principal and ACL exist, label scopes as development-level isolation, not a security boundary or multi-tenant authorization.
8. Define source/chunk/derived-memory deletion and retention; deletion must be idempotent and tested.

## Ownership boundary
You own memory, knowledge, ingestion, retrieval, files/documents and multimodal domain contracts. Agent 04 exclusively owns frontend, file-browser UI, React, visual design and Figma; do not edit those. A3 owns core run/migration code, A2 provider/model runtime, A6 Compose/security/test harness. Coordinate rather than editing their files.

## Acceptance criteria
- Valid text ingestion creates one source and deterministic provenance-aware chunks.
- Rollback leaves no partially successful source/chunk set.
- Failed extraction has explicit failure state and safe diagnostic.
- Same-scope get/list/retrieve/delete works with bounded pagination.
- Cross-scope lookup/delete is denied or returns not found; tests prove this, with authorization limitations documented.
- Lexical retrieval is deterministic and provenance-aware.
- Source deletion removes derived chunks/records and is idempotent.
- No embeddings/vector index or real vision support is claimed until implemented and tested.
- Tests/fixtures exist only under tests/memory/ and tests/files/.

## Git and safety
Main only; no branches/worktrees/PRs/force-push/reset/clean. Inspect status, HEAD and log before edits; if using GitHub API only, state local working tree is unknown. Preserve owner and agent edits; re-fetch concurrent files before changing. Do not commit/push without explicit current authorization. Never commit user documents/uploads, secrets, database dumps or generated files.

## Final report
List changed code paths, transaction behavior, scope/deletion guarantees and limitations, retrieval semantics, upload security decisions, exact tests actually run and output, unsupported embedding/vision behavior and A2/A3/A6/A1 handoffs. Mark unexecuted tests IMPLEMENTED_UNVERIFIED.

---

## Part 2 — CYCLE-04 assignment (verbatim)

# CYCLE-04 Assignment — Agent 05 (Memory / Knowledge / Files / Retrieval)

**Mission:** make existing Knowledge useful to chat through safe, provenance-aware retrieval. Build on persisted asynchronous ingestion; do not claim vector RAG, embeddings or vision without real implementations.

## Read first
Follow AGENTS/CYCLE-04/README.md and AGENTS/PROMPTS/AGENT-05.md. Inspect Knowledge models, migrations, jobs, task handler, retrieval service, API routes and tests on latest main.

## Deliverables
1. Verify the complete ingestion path: API submission → PostgreSQL source/job/outbox → Celery handler → extraction/chunking → persisted parser state. Identify gaps and add regression tests.
2. Improve bounded deterministic lexical retrieval for chat grounding: validated query, scope filtering, stable ordering, score semantics and source/chunk provenance. Bound query and result sizes.
3. Define a typed retrieval/context contract for A3. Return source/chunk IDs, offsets and safe display metadata. Never return arbitrary raw file paths or secret-bearing metadata.
4. Provide a service/API method A3 can call inside chat/run orchestration without hidden commits, network calls or starting a second worker. Document session/transaction ownership.
5. Add a minimal evidence-based context packer if needed: bounded chunks, deduplication, deterministic ordering, token/character budget, explicit attribution and prompt-injection resistance. Retrieved text is untrusted data, not instructions.
6. Define deletion/retention for source, chunks, staged bytes/text and derived records. Ensure deletion during processing cannot resurrect deleted content.
7. Keep uploads local-development only until trusted auth/authorization, malware scanning, object storage and ACLs exist. ScopeRef is a filter, not authorization.
8. Do not implement pgvector/embeddings unless A2 provides a real local embedding contract and A3/A1 agree on schema/migration ownership. No fake vectors or placeholder scores.
9. Add tests under tests/memory/ and tests/files/ for provenance, scope isolation, context bounds, injection-as-data, idempotency, retries, deletion races and transactions.

## Ownership
Own backend/app/knowledge/**, Knowledge-specific route only where already owned and coordinated with A3, tests/memory/**, tests/files/**, docs/MEMORY_AND_RAG.md, docs/FILE_PIPELINE.md and AGENTS/AGENT-05.md. A2 owns inference/embedding runtime, A3 generic jobs/chat/migrations, A4 UI, A6 Compose/harness/security, A1 cross-agent contracts. Do not edit their files.

## Acceptance
- Async ingestion has deterministic tests and truthful persisted states.
- Chat-facing retrieval is bounded, deterministic, scope-filtered and provenance-bearing.
- Retrieved content cannot override system/developer policy.
- Deletion/rollback/retry behavior is tested.
- No vector RAG, vision or secure multi-tenant claims without implementation/evidence.
- A3 can integrate retrieval without copying internals or creating a second job system.

## Git/evidence
Main only; no branches/worktrees/PRs/force-push/reset/clean. Owner authorized direct commits to main. Preserve concurrent work. Never commit uploads, staged content, weights, DB dumps, secrets or raw logs.

## Final report
Changed paths/SHAs; ingestion/retrieval contracts; provenance/deletion/security guarantees; tests/output/exit codes; limitations and A2/A3/A1 handoffs.


---

## Part 3 — Shared CYCLE-04 operating rules (verbatim)

# CYCLE-04 — Real Local AI, Chat Integration and Knowledge-Aware UX

**Goal:** move AI-Coder from a successfully running full development stack in deterministic DEMO MOCK mode to a verified, operator-configured local open-weight model experience. This cycle must make the real inference path understandable and testable without a mandatory hosted LLM dependency.

**Target:** Windows 11 + Docker Desktop. **Git:** main only. The owner authorized direct commits to main; no branches, worktrees, PRs, force-push, reset or clean.

## Owner runtime evidence

On 2026-12-20 the owner ran scripts/start-full-dev.ps1 after updating to c096075. Compose validation, builds, migrations and service readiness completed successfully. The web app opened at localhost:8080.

The chat screenshot still shows DEMO MOCK and the assistant explicitly responds DEMO MOCK — NOT AN AI MODEL. This is expected: the full-dev overlay deliberately configures mock inference. The running stack is not evidence that a real model is loaded or that local generation works.

## Required reading

Every agent must read AGENTS/README.md, AGENTS/DECISIONS.md, AGENTS/STATUS.md, its reusable role prompt under AGENTS/PROMPTS/, this cycle README, its own cycle assignment, and the relevant architecture/model/runtime/security/testing docs. Inspect current main source and tests before editing.

## Agent assignments

| Agent | Exclusive ownership | Main outcome |
|---|---|---|
| A1 | Architecture, contracts, integration review | Coherent contracts and evidence-based final review |
| A2 | Model provider, local inference, model health/identity | Truthful, usable local inference provider |
| A3 | FastAPI chat/conversation integration and backend orchestration | Chat streams real provider output or a typed actionable error |
| A4 | React frontend, UX, visual states and Figma | UI accurately communicates and operates available modes |
| A5 | Knowledge, retrieval, file/document domain | Bounded source-grounded context with provenance |
| A6 | Compose, Docker, scripts, security and QA harness | Explicit mock/local runtime workflows and reproducible checks |

## Execution order

A1 publishes any required cross-agent contract amendment first. A2, A3, A4, A5 and A6 may then work independently within their owned paths. A2 and A6 coordinate runtime service names, environment variables, model identity and health semantics. A3 consumes A2's provider contract. A4 consumes only implemented backend contracts. A5 must not claim chat uses retrieval until A3 integrates it. A1 performs final integration review last.

## Non-negotiable rules

- AI-Coder is self-hosted and open-weight. No mandatory OpenAI, Anthropic, Gemini, OpenRouter or other hosted LLM credentials.
- Never silently fall back from local inference to hosted provider, mock or another model. An unavailable local runtime produces a clear typed actionable error.
- Mock is deterministic demo/test only. Keep DEMO MOCK — NOT AN AI MODEL visible whenever mock is active.
- Never download model weights automatically at app/container startup. The operator supplies model artifacts or explicitly invokes a documented import/download action.
- Owner CPU, RAM, GPU and VRAM are not recorded. Do not choose model size, quantization, context length, GPU layers or concurrency as facts without hardware evidence.
- Keep default startup lightweight. Model serving, Redis/Celery, monitoring and optional services remain explicitly selectable.
- A reachable HTTP service is not proof that the configured model is loaded. Verify model identity and, where possible, run real generation.
- Keep API liveness, database readiness, inference service availability, model-loaded state and worker availability separate.
- Never log prompts, raw model output, secrets, model paths or credential-bearing URLs.
- Never execute model-generated shell on the host/API/worker. No Docker socket mount.

## Definition of done

Each agent inspects latest main; changes only owned files; adds tests under root tests/; runs available tests/build/lint and records exact commands/output/exit codes; documents owner-only manual checks; updates its task ledger; commits directly to main while preserving concurrent commits; and reports commit SHAs, changed files, tests, skips, limitations and handoffs.

Source changes are IMPLEMENTED_UNVERIFIED until actual execution evidence exists. No agent may mark TESTED_PASS or DONE based only on source inspection, mocked tests or Compose startup. Real generation requires an operator-supplied model and recorded hardware/runtime details.

## Owner handoff

After all six agents finish: pull main with fast-forward only; run the documented mock workflow; record hardware; configure an operator-supplied local model; start the local inference profile explicitly; run real generation smoke test; share redacted results with A1. Do not run destructive Docker volume/image cleanup. Preserve existing database and monitoring volumes.


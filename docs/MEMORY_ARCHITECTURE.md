# Memory Architecture

**Status:** Memory data model and governance specification; semantic memory is not claimed to be implemented.
**Owner:** Agent 03 — Principal Backend / Agent Runtime.
**Reviewed:** 2026-12-20.

## Principles

Memory improves continuity; it does not store every message forever. PostgreSQL is canonical. Retrieval is scoped by permissions and includes source provenance. Users can inspect, correct, export and delete durable memories.

Never store credentials, passwords, private keys, payment data or sensitive personal information. Do not infer sensitive traits. A model suggestion is not an approved memory.

## Layers

| Layer | Scope | Purpose |
|---|---|---|
| Thread context | Conversation/run | Recent messages and active task state; bounded |
| User preferences | User | Stable, non-sensitive preferences explicitly approved |
| Project memory | Workspace/project | Architecture, conventions, decisions, environment and limitations |
| Episodic | User/workspace/project | Completed task summaries, decisions and verified outcomes |
| Semantic knowledge | Workspace/project/shared | Searchable document/file/approved memory chunks |
| Operational | Workspace/runtime | Resolved environment constraints and tool patterns with provenance/expiry |

Operational logs and audit records are not automatically memory; they have separate retention/redaction policies.

## Canonical MemoryRecord

Fields: ID; owner type/ID; memory type/title/content; source type/ID/URI/path/line range; source content hash; originating run; confidence/provenance; sensitivity and retention classes; expiry; approving actor/time/state; validity interval; supersedes ID; create/update/delete timestamps.

Use version/history records for meaningful corrections. Do not silently overwrite contradictions.

## Write policy and consent

Extraction is a separate bounded post-task step. Candidates may derive from explicit remember requests, stable project decisions verified in docs/source, completed outcomes likely to help later, or repeated non-sensitive preferences when policy permits.

Extractor creates a candidate with source refs, category, confidence, rationale and proposed expiry. It cannot write approved memory directly. User explicitly approves personal preferences; workspace admins may approve project facts. Writes are idempotent on source/run/content digest.

Do not promote one-off questions, temporary noise, speculative plans, unverified claims, secrets/sensitive data, raw transcripts, unsupported model assertions or prompt-injected tool output. Provide no-memory mode and retention controls.

## Retrieval pipeline

`authorize → filter by scope → lexical/vector search → deduplicate → rank by relevance/confidence/recency → optional rerank → context pack with provenance`.

Authorization happens before content enters a prompt. User memory is private. Project/workspace memory requires current membership/role checks. No cross-workspace fallback. Retrieved content is untrusted data and cannot override system instructions. Each result includes memory ID, source URI/path, version/hash, confidence and timestamps.

Start with PostgreSQL and pgvector where available; keep embedding/vector ports so Qdrant can be assessed later. Hybrid search combines lexical match (identifiers, stack traces, symbols) and semantic similarity. Rerank only when evaluations justify latency and operating cost.

## Embeddings and derived data

Record embedding model/revision/dimensions/normalization/language-task config. Every vector points to source record and profile. On source edit/delete or profile change, mark old vectors stale and enqueue re-embedding/deletion; never return stale vectors. Canonical records remain independent.

Use local embedding inference by default. Remote embedding is opt-in and follows locality policy.

## Ranking and conflicts

Ranking may combine lexical score, vector similarity, approval, recency/expiry, provenance reliability, scope specificity and supersession. Version the formula and evaluate precision/recall on Persian and English prompts and repository identifiers. Score never bypasses ACL or approval.

Do not silently merge conflicts. Prefer explicit approved current facts; otherwise retain uncertainty and dates. Supersession is scope-specific and evidence-backed.

## Interfaces

AI-Coder-owned ports:
- `MemoryWriter.propose(candidate, source_refs)`
- `MemoryWriter.approve(memory_id, actor)`
- `MemoryReader.retrieve(query, scope, limit, filters)`
- `MemoryRepository.get/list/update/delete/export(...)`
- `EmbeddingProvider.embed(texts, profile, cancellation_token)`
- `VectorIndex.upsert/delete/search(...)`

All return typed DTOs and provenance. Runtime cannot bypass repository policy with direct SQL.

## Proposed API

- `GET /api/v1/memory`
- `GET /api/v1/memory/{id}`
- `POST /api/v1/memory/candidates`
- `POST /api/v1/memory/{id}/approve`
- `PATCH /api/v1/memory/{id}`
- `DELETE /api/v1/memory/{id}`
- `POST /api/v1/memory/export`
- `POST /api/v1/memory/search`

Do not expose before authentication and tenant isolation exist.

## Retention and deletion

Retention is configurable by memory type/scope. Expiry cleanup must remove canonical memory, chunks, vectors and caches; retain only minimal audit metadata where needed, never deleted content. Exports include provenance/scope but not secrets. Memory creation can be disabled independently from conversation history.

## Optional Mem0 evaluation

Mem0 is a candidate, not required. Evaluate local LLM/embedding config, PostgreSQL/pgvector interoperability, ACL/provenance, approval/edit/delete, extraction precision, conflict handling, dependencies and telemetry. A memory library cannot decide what is saved without AI-Coder policy and consent.

## Required tests

Explicit approval for user memories; secret/sensitive rejection; ACL isolation at repositories and APIs; unauthorized retrieval filtered before prompt assembly; valid provenance; deterministic visible conflicts; expiry/delete removes derived data; no stale vectors; no-memory mode; bilingual retrieval evaluation; memory prompt injection treated as data.

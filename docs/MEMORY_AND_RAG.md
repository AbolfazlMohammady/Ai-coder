# Memory and Retrieval Architecture

**Status:** Core data models and deterministic retrieval primitives implemented; production API integration is pending.

## Scopes

The `MemoryScope` contract defines five independent namespaces: conversation, user, project, workspace and knowledge base. Every persistence and retrieval operation requires `ScopeRef`, whose opaque `scope_id` is expected to come from a trusted identity/workspace authorization layer. Records include `scope_type`, `scope_id` and optional `owner_user_id`.

The current application does not yet implement authentication, membership or a trusted tenant resolver. A caller must not accept arbitrary scope identifiers from an untrusted request. This module's SQL filters are data isolation primitives, not authorization.

## Storage decision

PostgreSQL remains the source of truth. `KnowledgeSource`, `KnowledgeChunk` and `MemoryRecord` are SQLAlchemy models on the existing Base. Source text and metadata are canonical; embeddings are derived data.

pgvector is selected as the first vector-index candidate because it colocates vectors with scope metadata and transactional records. This commit does not install pgvector, issue CREATE EXTENSION, set a vector dimension or add a vector column. Those steps require an approved embedding profile and a migration. Qdrant (Apache-2.0) is deferred until measured volume, ingestion rate or retrieval latency demonstrates a separate vector service is justified. No second database is deployed.

## Retrieval pipeline

1. Validate source and trusted scope.
2. Parse into text with format-specific adapters.
3. Chunk with overlap and source character offsets.
4. Optionally call a configured real `EmbeddingAdapter`.
5. Filter by exact `scope_type` and `scope_id`, and exclude expired records.
6. Score lexical relevance; combine with cosine similarity only when actual query and document vectors are supplied.
7. Apply a deterministic lexical tie-breaker if needed.

`hybrid_search` is currently an in-memory reference implementation for scoring and tests, not a scalable SQL/pgvector query. `simple_rerank` is deterministic, not a learned reranker. The service validates embedding dimensions but does not persist vectors until a dimension-specific pgvector migration exists.

## Relevance and expiration

Lexical scoring combines unique-term coverage and capped term frequency. Hybrid score defaults to 35% lexical / 65% semantic when real embeddings are present. Expired records are excluded by retrieval and memory listing. No benchmark or retrieval-quality score is claimed; establish a versioned relevance set and report Recall@k, MRR/nDCG and cross-scope leakage tests before production use.

## Memory governance

Service functions support scoped create/list/delete, source references, confidence, visibility and optional expiration. Automatic extraction/promotion is intentionally absent: user-approved durable memory should be added only through an explicit consent flow. The UI/API for inspect, edit, export and retention settings is pending. Secrets and sensitive personal data must never be written to memory.

## Open-source study and licensing

- AnythingLLM: use local-first workspace document ingestion and onboarding concepts; repository identifies MIT. No source was copied.
- LibreChat: study project context, provenance and approval UX; repository identifies MIT. No source was copied.
- Open WebUI: study integration/knowledge boundaries only; current license has branding restrictions and is not adopted as source.
- pgvector: PostgreSQL-native vector extension; selected as the initial vector backend candidate.
- Qdrant: Apache-2.0, deferred.

## Limitations

No authentication or workspace-membership integration, HTTP upload endpoint, object storage, DB-backed hybrid query, pgvector migration/vector column, real embedding implementation, learned reranker, automatic memory extraction, user-facing edit/export UI, scheduled expiry cleanup or retrieval benchmark is included yet.

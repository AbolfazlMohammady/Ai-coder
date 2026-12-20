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

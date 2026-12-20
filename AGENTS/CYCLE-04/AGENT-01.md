# CYCLE-04 Assignment — Agent 01 (CTO / Architecture / Integration)

**Mission:** coordinate the six-agent cycle that turns the working DEMO MOCK stack into a coherent local-model product. Own architecture and integration review, not implementation of other agents' code.

## Read first
Follow AGENTS/CYCLE-04/README.md and AGENTS/PROMPTS/AGENT-01.md. Inspect current source and latest main; distinguish observed implementation from planned behavior.

## Deliverables
1. Audit the real-chat path end to end: frontend submit, conversation API, provider selection, local runtime, streamed response and persisted assistant message. Cite exact paths, functions and API contracts.
2. Publish a decision amendment only if needed for CYCLE-04: provider/model identity, runtime endpoint configuration, stream/error contract and boundary between model tool-call proposals and A3 tool execution. Do not contradict D-003, D-014, D-017 or ADR-018.
3. Define an integration matrix for A2/A3/A4/A5/A6: owned files, consumed contracts, dependencies, acceptance commands and required evidence.
4. Review A2 model readiness. Reachable endpoint, model catalog, exact model loaded and successful generation are distinct states.
5. Review A3 chat/provider integration and ensure local upstream failures never become generic success or hidden fallback.
6. Review A4 UI against actual API fields. No fabricated model picker entries, tool activity or capability claims.
7. Review A5 retrieval terminology, provenance, scope limitations and deletion behavior.
8. Review A6 Compose profiles, model mounts, private networking, startup behavior, health checks and test runner.
9. After all agents report, reconcile AGENTS/STATUS.md, AGENTS/DECISIONS.md, docs/ARCHITECTURE.md and docs/IMPLEMENTATION_ROADMAP.md to observed code and evidence.

## Owned files
Architecture/decision/status documentation only: AGENTS/DECISIONS.md (contract amendments only), AGENTS/AGENT-01.md, AGENTS/STATUS.md (final reconciliation only), docs/ARCHITECTURE.md, docs/IMPLEMENTATION_ROADMAP.md and a new docs/CYCLE-04_INTEGRATION.md.

Do not modify provider implementation, backend route/runtime code, frontend, Knowledge implementation, Compose or another agent's ledger.

## Acceptance
- Traceable real local chat path and failure-mode matrix.
- Every cross-agent contract has a named owner and compatibility expectations.
- Mock, runtime reachable, configured model loaded and successful generation are distinct.
- No unsupported model-quality, speed, hardware or feature claims.
- Final status reflects exact test evidence; source-only work is never labelled tested.
- Final review identifies concrete conflicts and blockers.

## Verification
Source inspection is not Docker, PostgreSQL, Redis, model loading, browser QA or generation. Claim execution only when actual output is available.

## Git
Main only; no branches, worktrees, PRs, force push, reset or clean. Owner authorized direct commits to main. Preserve concurrent changes and re-fetch before modifying shared files. If using GitHub only, local working-tree status is unknown.

## Final report
Changed docs, decisions, code evidence, findings by agent, exact tests/results reviewed, unverified behavior, blockers and owner-run acceptance steps.

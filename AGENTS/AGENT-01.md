# Agent 01 — CTO / Architecture

**Role:** System architecture, open-source research, contracts and roadmap  
**Previous milestone:** Architecture documents delivered (reported; docs verified on main).  
**Current cycle:** CYCLE-02 — Code-to-Architecture Traceability  
**Status:** IN_PROGRESS

## Findings from current source review
- Current repo has React 19/Vite, FastAPI, PostgreSQL and a text-streaming local inference adapter.
- Compose defines llama.cpp under a `cpu` profile; the default MODEL_FILE is a placeholder.
- API startup still calls `Base.metadata.create_all`; Alembic is absent.
- Conversations/messages have no user/workspace ownership.
- No durable worker, AgentRun persistence, run event replay, permission engine or real MCP execution was found in inspected code.
- Knowledge model exists; embedding values are not persisted to pgvector.
- Frontend is an improved chat UI, but agent/projects/files UI is not backed by APIs.

## CYCLE-02 tasks
1. Inspect actual source, Compose and tests. Build a traceability matrix mapping every capability in the roadmap to implementation path, API route, DB table, test and status.
2. Reconcile contradictions in README, architecture, model-serving and deployment docs. Clearly distinguish local OpenAI-compatible transport from OpenAI-hosted service.
3. Define a minimal Windows + Docker Desktop profile. Keep default dependencies limited, make GPU runtimes and auxiliary services opt-in, avoid automatic model downloads and bound CPU/RAM/context/concurrency.
4. Define contracts for A2/A3/A5 that prevent provider, run-event, memory-scope and migration assumptions from drifting.
5. Review the other agents' CYCLE-02 code against acceptance criteria. Record blockers and exact file references.
6. Update architecture/roadmap docs only where actual source evidence requires it.

## Acceptance criteria
- Traceability matrix covers model serving, auth, migrations, durable runs, tools, MCP, skills, sandbox, knowledge, vision and UI.
- No feature is called implemented without source and test evidence.
- Local PC profile is realistic and low-resource.
- Cross-agent contract decisions are explicit and versioned.

## Constraints
Main only; never create branch/worktree/PR; no force push, hard reset or clean; preserve owner changes; commit only if authorized. Put tests under `tests/`. Report exact results.
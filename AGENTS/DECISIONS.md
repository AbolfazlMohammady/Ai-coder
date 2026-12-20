# Cross-Agent Decisions and Contracts

## D-001 — Main-only Git policy
All six agents work directly on `main`. Do not create branches, worktrees or PRs. Never force-push or run destructive reset/clean commands. Inspect `git status` and the recent log before editing. Commit/push only with owner authorization.

## D-002 — Local-PC-first development
The active target is the owner's personal Windows PC with Docker Desktop, not a server. Optimize for fast startup, bounded CPU/RAM, minimal background services and a clear CPU-only fallback. GPU support is optional and must be explicitly enabled only when present.

## D-003 — No mandatory hosted LLM
Default inference must be self-hosted. External paid providers are not required and cannot be silently selected as fallback. An OpenAI-compatible protocol is allowed only as a local transport contract.

## D-004 — One canonical test directory
All test code, fixtures, compose overrides and test documentation created by agents must live under `tests/`. Production tests may invoke backend/frontend commands, but their orchestration entry point is in this directory. Generated output belongs in `tests/results/` and must not contain secrets.

## D-005 — Evidence-based status
Writing code is not proof of working behavior. Use `IMPLEMENTED_UNVERIFIED` until the owner provides local Docker test output or a real CI run passes. Record failing output; do not hide or overwrite it.

## D-006 — Frontend / Figma
A4 (Frontend / Product Design) is the owner of Figma-related design work. Figma is an optional design collaboration/reference tool, not a runtime dependency. The app must remain buildable without Figma credentials or plugin connectivity.

## D-007 — Resource-conscious Compose
Do not start PostgreSQL, Redis, multiple inference engines, browser automation, observability stacks and workers all by default. Use Compose profiles and service dependency boundaries. The default development command should start only the minimal services needed for the current milestone. No model download on startup.

## D-008 — Cross-agent ownership
A1 owns architecture/contracts; A2 owns inference/model runtime; A3 owns backend/agent execution; A4 owns frontend; A5 owns memory/files/multimodal; A6 owns Compose/security/test harness. Changes to shared API or database contracts require a decision note and coordinated updates.

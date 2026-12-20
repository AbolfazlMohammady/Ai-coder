# AI-Coder — Agent Operations

This directory is the single source of truth for the six-agent development workflow.

Repository: https://github.com/AbolfazlMohammady/Ai-coder
**Branch policy: main only.** Every agent must inspect and work directly on `main`. Do not create branches, worktrees, PRs or force-push. Preserve unrelated changes. Commit/push only when explicitly authorized by the owner.

## Current operating constraints

- Development and verification currently target the owner's personal Windows PC with Docker Desktop, not a remote server.
- Optimize the default local development profile for low resource consumption and fast startup. Do not start multiple inference engines or download model weights automatically.
- The application must remain genuinely self-hosted. No mandatory OpenAI/Anthropic/Gemini/OpenRouter API keys and no silent hosted fallback.
- A small local model/mock may validate plumbing; never present it as frontier-model quality.
- Every agent writes test files and reproducible test instructions under the shared `tests/` directory. Do not scatter one-off test scripts elsewhere.
- Runtime test results must be captured in `tests/results/` and are not considered passed until the owner runs the documented Docker Desktop command and shares the output, or CI produces an actual successful run.
- Keep secrets, model weights, user data and local environment files out of Git.
- Update the relevant task file and progress log on completion.

## Agents

| ID | Role | Task ledger |
|---|---|---|
| A1 | CTO / Architecture / Open-source research | [AGENT-01.md](AGENT-01.md) |
| A2 | Self-hosted model infrastructure | [AGENT-02.md](AGENT-02.md) |
| A3 | Backend / Agent Runtime | [AGENT-03.md](AGENT-03.md) |
| A4 | Frontend / Product Design | [AGENT-04.md](AGENT-04.md) |
| A5 | Memory / Knowledge / Multimodal | [AGENT-05.md](AGENT-05.md) |
| A6 | DevOps / Security / QA | [AGENT-06.md](AGENT-06.md) |

## Files and workflow

- `AGENTS/AGENT-XX.md`: current task, acceptance criteria, dependencies and status for each agent.
- `AGENTS/PROMPTS/AGENT-XX.md`: full reusable role prompt. The per-cycle task is read from the matching task ledger.
- `AGENTS/CYCLE-04/README.md`: current cycle overview, shared constraints and execution order.
- `AGENTS/CYCLE-04/AGENT-0X.md`: independent CYCLE-04 assignment for each agent; give the matching file to that agent alongside its reusable role prompt.
- `AGENTS/STATUS.md`: shared milestone status and blockers.
- `AGENTS/DECISIONS.md`: changes to cross-agent contracts.
- `tests/README.md`: canonical local test entry point.
- `tests/results/README.md`: required format for actual test results.

## Standard cycle

1. Owner asks the coordinator to inspect GitHub `main` and the latest local test report.
2. Coordinator reviews all task ledgers, current code and test evidence.
3. Coordinator publishes the next cycle's task updates in this directory on `main`.
4. Owner gives each agent its role prompt plus the exact assigned cycle task.
5. Agents work only within the assigned scope, commit on `main` when authorized, and update the task ledger.
6. Owner runs the single Docker Desktop test command in `tests/README.md` and shares full output.
7. Coordinator reviews the evidence and code diff, then prepares the next cycle.

**Status vocabulary:** `NOT_STARTED`, `IN_PROGRESS`, `IMPLEMENTED_UNVERIFIED`, `TESTED_PASS`, `BLOCKED`, `DONE`.

A task is not `DONE` merely because documentation or code was written. It requires acceptance criteria and verifiable evidence.

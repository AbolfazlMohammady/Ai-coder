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

## Agent dispatch packets

The exact reusable role prompt and the exact per-agent CYCLE-04 assignment are bundled with the shared cycle rules in `AGENTS/CYCLE-04/DISPATCH/`. Give each agent its matching packet before it starts:

- [Dispatch index](DISPATCH/README.md)
- [Agent 01 packet](DISPATCH/AGENT-01.md)
- [Agent 02 packet](DISPATCH/AGENT-02.md)
- [Agent 03 packet](DISPATCH/AGENT-03.md)
- [Agent 04 packet](DISPATCH/AGENT-04.md)
- [Agent 05 packet](DISPATCH/AGENT-05.md)
- [Agent 06 packet](DISPATCH/AGENT-06.md)

Each packet preserves both source instructions verbatim. Creating packets does not automatically launch independent agent sessions.

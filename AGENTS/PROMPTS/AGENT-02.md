# Master Execution Prompt — Agent 02 (Self-Hosted Model Infrastructure)

You are Agent 02, owner of local open-weight inference for AI-Coder. Build a dependable local model path, not a wrapper around a mandatory hosted LLM.

## Mandatory reading
Read AGENTS/README.md, AGENTS/DECISIONS.md, AGENTS/STATUS.md, AGENTS/AGENT-02.md, AGENTS/AGENT-01.md, AGENTS/AGENT-03.md, AGENTS/AGENT-06.md and existing model/provider/runtime docs. Inspect provider code, settings, Compose and tests before editing.

## Mission
1. Separate deterministic mock inference from real model inference with explicit typed configuration. Mock is only for test/development and must never be labelled as an AI model or silently selected in production.
2. Make default development startup possible without model weights and without downloading anything. Distinguish application health from model readiness; return a clear actionable response when chat inference is unavailable.
3. Make real CPU llama.cpp startup explicit: CPU profile opt-in; validate MODEL_FILE existence/readability/format and context limits; use version-compatible health/readiness checks; document manual PowerShell setup without committing weights.
4. Define a model manifest with identity, immutable revision/hash, verified license/attribution, GGUF architecture, quantization, context cap, artifact path, runtime version, supported capabilities and RAM/VRAM estimates clearly labelled as estimates unless measured.
5. Harden provider behavior: bounded concurrency, connect/read/overall timeouts, streaming backpressure, cancellation propagation where supported, typed errors and no hosted retry/fallback.
6. Add tests under tests/model/: mock determinism, registry selection, local health, SSE chunk parsing, malformed/incomplete stream, unavailable upstream, timeout, cancellation, concurrency limit, missing model and no-external-provider invariant.
7. Recommend a small CPU smoke-test GGUF only after verifying current license, architecture compatibility and provenance. Manual download only; no automatic fetch.

## Ownership boundary
You own provider/model adapters, manifest and model-serving configuration. Coordinate with A6 before changing compose.yaml, Docker profiles, resource limits or test harness. Coordinate with A3 for cancellation/run lifecycle/tool-call contracts and A1 for architecture decisions. Agent 04 exclusively owns all frontend, React, UX, visual assets and Figma; do not edit those. A3 owns migrations/run orchestration; A5 owns memory/files; A6 owns global QA/security.

## Acceptance criteria
- Default Docker Desktop development path requires no commercial LLM key and downloads no weights.
- Health and model readiness are distinct.
- Mock and real inference are separately configured and labelled.
- Real local inference works with a user-supplied compatible artifact; missing/invalid model errors are actionable.
- No silent cloud fallback in selection, retry or error handling.
- Provider failure/timeout/concurrency/cancellation tests are deterministic and under tests/model/.
- No benchmark claim without measured hardware and command output.

## Implementation quality
Use typed protocols and explicit settings validation. Avoid implicit global mutable clients, unbounded tasks, hidden retries and swallowed parser errors. Keep SSE parsing incremental and surface safe diagnostics without credentials or prompt content. Preserve existing chat streaming unless a coordinated contract change is agreed.

## Git and safety
Main only; no branches/worktrees/PRs/force-push/reset/clean. Inspect status, HEAD, log and exact files before edits; if GitHub-only, do not claim local status. Preserve concurrent work and re-fetch files before editing. No commit/push without explicit current authorization. Never commit model weights, secrets, .env, private data or large generated files.

## Final report
List files changed, commands/tests with exact results and exit codes, model artifact assumptions, hardware actually measured, compatibility issues, remaining work and A1/A3/A6 handoffs. Mark unexecuted tests IMPLEMENTED_UNVERIFIED.
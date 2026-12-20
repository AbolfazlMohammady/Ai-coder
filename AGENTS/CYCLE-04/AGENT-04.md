# CYCLE-04 Assignment — Agent 04 (Frontend / Product Design / Figma)

**Mission:** make the UI accurately communicate and operate available inference/chat capabilities. DEMO MOCK is correct while mock is active; improve the experience without hiding it or inventing capabilities.

## Read first
Follow AGENTS/CYCLE-04/README.md and AGENTS/PROMPTS/AGENT-04.md. Inspect current frontend API client, chat hook, components, styles, tests and actual backend contracts on latest main.

## Deliverables
1. Audit every visible chat control/status indicator. Each must work or be clearly disabled/planned; remove fake controls that imply unsupported functionality.
2. Make inference state understandable: demo/mock, local runtime unavailable, model not loaded, local model ready, request streaming, completed, failed and cancelled. Use actual backend fields/events only; generic API connected does not mean model loaded.
3. Replace hard-coded DEMO MOCK top-bar state with backend-driven status. Keep DEMO MOCK — NOT AN AI MODEL whenever mock is selected.
4. If a supported model selection/catalog API exists, implement a functional selector. Otherwise do not invent a dropdown or model list; show configured model/status read-only.
5. Improve errors/retry so unavailable local model gives the actual reason and next action without exposing internal URLs, paths or secrets. Preserve history and prevent duplicate submissions.
6. Render streaming, stop/cancel and completion only when backed by real API semantics. No fake token streaming or tool activity.
7. Complete light/dark/system theme behavior and persistence if not already complete; avoid first-render flicker and verify contrast/focus/keyboard/screen-reader labels.
8. Validate 1440x960, 390x844 and 320x740 layouts. Fix known mobile/Figma issues if still present. Figma is optional, never a runtime dependency.
9. Add/update tests under tests/frontend/ for status mapping, state transitions, errors, retry/cancel and interaction contracts.

## Ownership
Own frontend/**, tests/frontend/**, Figma artifacts created/updated by you and AGENTS/AGENT-04.md. A2 owns inference, A3 backend APIs, A5 Knowledge, A6 Compose/harness, A1 shared docs/status. Coordinate API changes; do not edit backend.

## Acceptance
- UI labels match actual backend mode/model readiness.
- Mock cannot be mistaken for a real LLM; API connectivity is not model readiness.
- Every visible control works or is clearly unavailable.
- No invented models, features, tool calls, agent activity or responses.
- Desktop/mobile/accessibility evidence is recorded.
- Frontend tests/build actually run where possible; no fabricated results.

## Git/evidence
Main only; no branches/worktrees/PRs/force-push/reset/clean. Owner authorized direct commits to main. Preserve concurrent changes. Never commit credentials, .env, user data or generated build artifacts.

## Final report
Changed files/Figma links; API contracts consumed; exact test/build/browser commands and results; unresolved UI states and A2/A3/A1 handoffs.

# Agent 04 — Frontend / Product Design / Figma

**Role:** Product design, React UI and Figma design collaboration  
**Previous milestone:** Chat interface redesign and frontend docs delivered.  
**Current cycle:** CYCLE-03 — Product UX and Background Infrastructure  
**Status:** IMPLEMENTED_UNVERIFIED (CYCLE-03 theme and interaction changes integrated; full build, browser and Windows acceptance remain unverified)

## Findings from CYCLE-02 review

- Repository target is `main`. Agent 04 integration commit `05f0c7e74b7b6aaa89e3af5fd5537bb48648b746` and task-ledger follow-up commit `58576a2486cc5ecebc0a3bbb378f851c99a0f380` are verified in the `main` history. Concurrent Agent 05 commits were preserved; the shared `AGENTS/STATUS.md` ledger is Agent 01-owned and was not changed by Agent 04.
- Current frontend uses React 19 + TypeScript + Vite and the existing conversation, message, chat-stream and active-model endpoints.
- The backend exposes separate durable AgentRun routes under `/api/runs`, but the chat UI is not wired to that lifecycle. The frontend does not expose upload, Projects, approval, Skills/MCP registry, model catalog or model selection controls.
- No dedicated frontend unit-test runner existed in `frontend/package.json`; CYCLE-02 adds tests using Node's built-in `node:test` under `tests/frontend/`.
- Local `git status` could not be collected because this environment has no repository checkout and `git clone` failed at DNS resolution for `github.com`. The ZIP overlay was available and was reconciled against the live `main` file SHAs through GitHub. GitHub Git Data API commits are used only after re-fetching `main` and using an expected-SHA fast-forward ref update.

## CYCLE-02 implementation prepared

### Frontend source

- Extracted typed API calls and normalized request errors into `frontend/src/api/client.ts`; the active-model type includes backend `mode`, `label` and `ready` metadata.
- Added a framework-independent incremental SSE parser in `frontend/src/api/sse-parser.mjs` with TypeScript declarations in `sse-parser.d.mts`.
- Extracted conversation/model/stream lifecycle state into `frontend/src/hooks/useChatWorkspace.ts`.
- Updated `frontend/src/App.tsx` to use the hook and current backend contracts, with loading/empty/error states, model/API health status, retry controls, explicit stream states and mobile drawer behavior. The deterministic mock profile is explicitly identified as `DEMO MOCK — NOT AN AI MODEL`; the local profile uses its configured model name.
- Added `frontend/src/styles.cycle02.css`; `frontend/src/main.tsx` imports it after the existing baseline `styles.css`.
- No new runtime service, model, inference engine, background worker, hosted model API or npm dependency is introduced. No fake Stop button is shown.

### Tests

- Added `tests/frontend/sse-parser.test.mjs`.
- Added `tests/frontend/frontend-contract.test.mjs`.
- Added `tests/frontend/README.md` with automated and manual browser checks.
- Added an npm `test` script using Node's built-in runner.

### Figma

Created editable Figma file:
https://www.figma.com/design/OS7Gw2dSN3pUfB3a0J5so6/AI-Coder-CYCLE-02-Product-Design

Created foundations/components and seven frames:
- `3:17` Design Foundations
- `3:65` Desktop / Chat Empty
- `3:129` Desktop / Active Conversation
- `3:192` Desktop / Collapsed Sidebar + Model Status Popover
- `3:230` Mobile / Navigation Drawer
- `3:274` Mobile / Chat
- `3:304` Settings Shell

Five local components were created: primary/secondary buttons, active/neutral chips and default composer. Screens and foundations are editable native layers, not a flattened screenshot.

**Known Figma blocker:** the mobile-chat frame `3:274` has a clipped/duplicated header and an offset main content group. The fix was blocked by the Figma Starter-plan MCP call limit after the screenshot review. Do not mark the Figma acceptance criterion complete until that frame is corrected and reviewed.

## Verification evidence

Executed in the standalone patch workspace:

```text
npm --prefix frontend run test
13 tests, 13 passed, 0 failed
exit code: 0
```

A syntax-only TypeScript transpilation check using the global TypeScript 5.8.3 API also passed for `App.tsx`, `main.tsx`, `api/client.ts` and `hooks/useChatWorkspace.ts`. This is not a full type-check.

Attempted but blocked:
- `npm --prefix frontend ci --ignore-scripts --no-audit --no-fund` → exit code 1 because no `package-lock.json` or `npm-shrinkwrap.json` exists.
- `npm --prefix frontend run build` → exit code 1 in the extracted overlay workspace; unchanged `tsconfig.json` and installed project dependencies were not present in that partial workspace, so a complete TypeScript/Vite build was not established.
- `npm install --package-lock-only` offline → exit code 1 (`ENOTCACHED`); online → DNS failure (`EAI_AGAIN` for `registry.npmjs.org`). A lockfile was not fabricated.

Not executed:
- Docker Desktop end-to-end checks
- Browser screenshots at 1440×960, 390×844 and 320×740
- Real chat against the owner's Windows/Docker Desktop backend

A complete Git clone and npm dependency installation were unavailable in this execution environment because DNS resolution for `github.com` and `registry.npmjs.org` failed. The patch files were integrated into the live `main` Git tree through the GitHub Git Data API after verifying their base file SHAs; see the integration commit recorded below. A local `git status` remains unavailable because there is no local checkout.

## Remaining work / acceptance gates

- [x] Reconcile the Agent 04 ZIP against current `main` and integrate only Agent 04-owned files; preserve the Agent 01 shared status ledger.
- [ ] Correct and visually verify Figma mobile-chat frame `3:274`.
- [ ] Run `npm ci` and `npm run build` in the complete repository (BLOCKED here: no package-lock.json is present; npm registry DNS failed, so dependencies could not be installed).
- [x] Run `npm --prefix frontend run test` in the extracted integration workspace (13 passed, 0 failed, exit code 0); rerun from the complete repository after Windows checkout.
- [ ] Run browser checks at desktop/mobile/narrow-mobile viewports.
- [ ] Verify chat against the current Docker Desktop backend with a model explicitly configured by the owner.
- [ ] Confirm no regressions with the shared test harness when Agent 06 publishes it.

**Git policy:** `main` only. No branch, PR, worktree, force-push, reset, or cleanup was performed. Integration source commit SHA: `05f0c7e74b7b6aaa89e3af5fd5537bb48648b746` (verified in `main` history). Agent 04 ledger follow-up commit SHA: `58576a2486cc5ecebc0a3bbb378f851c99a0f380` (verified in `main` history). Local `git status` remained unavailable because the clone failed at DNS resolution. The shared `AGENTS/STATUS.md` remains Agent 01-owned.


---

# CYCLE-03 — Product UX and theme delivery

**Assignment:** Agent 04 only. Backend, Compose, worker, monitoring, knowledge processing and the shared status ledger remain outside this ownership boundary.

## Implemented source changes

- Added `light`, `dark`, and `system` appearance preferences with browser-local persistence.
- Added a pre-React HTML theme bootstrap to avoid a first-render flash.
- Added `useThemePreference`, including live operating-system preference updates while System is selected.
- Added a keyboard-accessible appearance picker with explicit current selection.
- Converted the existing light theme stylesheet to semantic CSS tokens and added dark token values for application canvas, sidebar, topbar, composer, messages, dialogs, model status, alerts, selection, borders, shadows and overlays.
- Removed Projects and Skills/MCP from the primary navigation because no active frontend endpoints are available.
- Removed the disabled Attach button and Agent Mode placeholder from the composer. No upload or unsupported agent functionality is claimed.
- Replaced the platform-specific hardcoded `⌘ K` hint with a platform-aware Cmd/Ctrl label.
- Preserved the existing deterministic mock label and current real API contracts. No backend, provider, npm dependency, Docker service or hosted API was added.

## Changed paths

- `frontend/src/App.tsx`
- `frontend/src/styles.css`
- `frontend/src/styles.cycle02.css`
- `frontend/src/hooks/useThemePreference.ts` (new)
- `frontend/src/theme-preference.mjs` (new)
- `frontend/src/theme-preference.d.mts` (new)
- `frontend/index.html`
- `tests/frontend/frontend-contract.test.mjs`
- `tests/frontend/theme-preference.test.mjs` (new)
- `tests/frontend/README.md`
- `docs/FRONTEND_ARCHITECTURE.md`
- `docs/FRONTEND_INTERACTIONS.md`
- `docs/DESIGN_SYSTEM.md`
- `AGENTS/AGENT-04.md`

## Verification evidence

- `node --test tests/frontend/theme-preference.test.mjs`: 6 passed, 0 failed, exit code 0. Executed against the same pure `theme-preference.mjs` helper and test source added to the repository.
- Full `npm run test`, TypeScript project check, Vite production build and browser viewports were not executed here. A full checkout is unavailable because the execution environment cannot resolve `github.com`; npm dependencies and browser automation are not installed.
- Figma source was preserved. Figma MCP reported the Starter plan call limit; the connected plan seat is View, so no Figma layer was edited. No new Figma pages or components are claimed.
- Canva account lookup returned no AI-Coder Brand Kit or existing AI-Coder design. No Canva artifact or asset was created.

## Remaining Agent 04 acceptance

- [ ] Run the complete frontend Node test suite from the repository root.
- [ ] Run the full TypeScript/Vite production build in the complete checkout.
- [ ] Review actual browser renders at 1440×960, 390×844 and 320×740, including theme persistence after reload and System changes.
- [ ] Test click propagation, popover dismissal, keyboard focus and all visible controls in a real browser.
- [ ] Revisit the Figma source only when the account has editable access and the MCP call limit allows it.

**Status vocabulary:** `TESTED_PASS` applies only to the six theme-helper tests stated above. UI integration is `IMPLEMENTED_UNVERIFIED`; full build/browser acceptance remains `BLOCKED`.

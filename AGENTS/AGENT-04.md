# Agent 04 — Frontend / Product Design / Figma

**Role:** Product design, React UI and Figma design collaboration  
**Previous milestone:** Chat interface redesign and frontend docs delivered (reported; source and docs present).  
**Current cycle:** CYCLE-02 — Claude-Inspired UI Polish + Figma Source of Truth  
**Status:** IN_PROGRESS

## Findings
- `frontend/src/App.tsx` contains the main chat shell and real conversation/model endpoints.
- API currently exposes conversations, messages, chat stream and active model only.
- Projects, file uploads, actual agent-run timeline, approval, stop/cancel and model switching are not implemented in the backend yet.
- Frontend build and browser screenshot verification have not been run.

## CYCLE-02 tasks
1. Use the connected Figma plugin to create an editable AI-Coder file with design system foundations and desktop/mobile frames: Chat empty state, active chat, expanded/collapsed sidebar, model status popover, responsive mobile navigation and settings shell. Record the actual Figma URL.
2. Treat Claude as visual/interaction reference, not instruction to copy logo/trademark/assets. Achieve comparable calm layout, refined typography, whitespace, composer, sidebar, content width and states; preserve AI-Coder identity.
3. Inspect the actual React app at desktop and mobile sizes. Fix measurable layout and accessibility issues; do not invent advanced backend capabilities.
4. Refactor large App.tsx only where it reduces complexity; extract typed API client and chat hooks/components if practical without changing behavior.
5. Add robust streaming states: connecting, streaming, completed, failed, empty response and disconnected API. Do not add a fake Stop button until backend cancellation endpoint exists.
6. Add loading/empty/error states for conversation and model status; avoid false green/healthy status when endpoint unavailable.
7. Add visual/unit tests under `tests/frontend/` and document screenshot/viewport verification steps.

## Acceptance criteria
- Actual Figma file/frame URLs and tokens are documented.
- `npm ci` and `npm run build` pass.
- Chat works with actual current backend.
- No fake Projects/Agent/MCP/Skills buttons are presented as functional.
- Mobile and keyboard navigation are checked.
- All tests under `tests/frontend/`.

**Figma assignment:** You are the only agent assigned to Figma. Main only; no branches/worktrees/PRs/force-push/destructive resets. Commit only with owner authorization.
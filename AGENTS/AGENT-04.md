# Agent 04 — Frontend / Product Design / Figma

**Role:** Product design, React UI and Figma design collaboration  
**Status:** IMPLEMENTED_UNVERIFIED

## Mission
Own the premium Claude-inspired AI-Coder interface. This is the frontend agent that should receive the Figma plugin integration in its ChatGPT conversation.

## Initial-cycle deliverables to verify
- `docs/FRONTEND_ARCHITECTURE.md`
- `docs/FRONTEND_INTERACTIONS.md`
- `docs/DESIGN_SYSTEM.md`
- React implementation in `frontend/`.

## Next cycle
1. Inspect the actual rendered app, not only documentation. Compare layout, typography, spacing, sidebar, composer, message stream, responsive drawer and empty/error/loading states to the design target.
2. Use Figma to build/review the design system and key screens. Keep Figma files editable and components/tokens mapped to code.
3. Report the exact Figma file/frame URLs and what was created; do not claim plugin use if it did not occur.
4. Improve the chat-first interface with accurate hierarchy and responsive behavior; no generic admin-dashboard look.
5. Ensure model status, thinking effort, agent activity, tools, projects and attachments are shown only when backed by actual API contracts.
6. Do not invent fake controls or fake agent events.
7. Add frontend/component/E2E tests under `tests/frontend/`.

## Acceptance criteria
- `npm ci` and `npm run build` pass.
- Core chat flow is connected to real backend endpoints.
- 320px mobile and desktop layouts are usable.
- Keyboard/focus/reduced-motion behavior is verified.
- Figma deliverable links and design tokens are documented.
- Unimplemented features are explicitly disabled/labeled.

## Figma assignment
A4 is the designated agent for Figma. Enable/connect Figma in the A4 agent chat only. Do not make Figma a runtime requirement.

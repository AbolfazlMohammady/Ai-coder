# Frontend Interactions

**Status:** Documents current behavior. Planned items are not implemented unless explicitly stated.  
**Date:** 2026-12-20

## Implemented

| Surface | Interaction | Data/capability |
|---|---|---|
| New chat | Creates and selects a conversation | `POST /api/conversations` |
| Recent conversations | Loads and opens a conversation | `GET /api/conversations`, `GET /api/conversations/{id}/messages` |
| Chat composer | Multiline input; Enter sends; Shift+Enter adds newline | Local input state |
| Streaming answer | Appends server deltas into the active assistant message | `POST /api/conversations/{id}/chat` SSE |
| Stream error | Shows dismissible inline error | SSE error event / request failure |
| Conversation search | Opens with Ctrl/Cmd+K; filters loaded titles; Escape closes | Client-side filtering |
| Sidebar | Collapses on desktop; drawer and backdrop on mobile | Local layout state |
| Model profile display | Shows model, engine, deployment and endpoint health | `GET /api/models/active` |
| Prompt suggestions | Places a starter prompt in the composer | Local input state |

## Explicitly unavailable / planned

| Surface | Why it is unavailable |
|---|---|
| Model switching | Current API exposes only active model metadata, not a catalog or selection endpoint |
| Thinking effort selector | No reasoning-effort request contract |
| Agent mode | No agent run lifecycle or agent-mode API |
| Stop generation | No server cancellation endpoint or durable run identifier |
| File/image attachments | No upload endpoint or message attachment contract |
| Voice input | No audio capture/transcription contract |
| Projects | No project/workspace endpoints |
| Skills, tools and MCP | No registry or permission/connection endpoints |
| Settings | No user preference/authentication API |
| Dark theme | Initial light tokens only; no theme setting |
| Edit/regenerate/copy message actions | Not yet implemented because message mutation/regeneration behavior has no backend contract

These entries remain visually disabled or absent. Do not replace them with no-op buttons.

## Keyboard and responsive behavior

- Enter: send, except during IME composition.
- Shift+Enter: newline.
- Ctrl/Cmd+K: open conversation search.
- Escape: close search/model information popover.
- Below 760px: navigation opens as a drawer and closes after conversation selection.
- Focus-visible outlines and reduced-motion behavior are provided by the design tokens/styles.

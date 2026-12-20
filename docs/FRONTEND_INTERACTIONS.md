# Frontend Interactions

**Status:** CYCLE-02 behavior contract; browser verification pending.  
**Backend source of truth:** current FastAPI API only.

## Implemented in the CYCLE-02 source patch

| Surface | Behavior | Source/API |
|---|---|---|
| New chat | Creates and activates a conversation | `POST /api/conversations` |
| Recent conversations | Loading, empty and retryable error states | `GET /api/conversations` |
| Open conversation | Loading state, persisted message list, mobile drawer close | `GET /api/conversations/{id}/messages` |
| Composer | Multiline input; Enter sends; Shift+Enter adds newline; IME composition is respected | Local state |
| Chat stream | Explicit connecting, streaming, completed, empty and failed states | `POST /api/conversations/{id}/chat` SSE |
| Model status | Shows model/engine/deployment/health and explicit retry; mock mode is labelled `DEMO MOCK — NOT AN AI MODEL` | `GET /api/models/active` |
| API availability | Checking, connected and disconnected states; retry control | Conversation/model endpoints |
| Conversation search | Ctrl/Cmd+K opens; Escape/backdrop closes; filters loaded titles | Client-side filtering |
| Navigation | Desktop collapse and mobile drawer/backdrop | Local state |
| Suggestions | Prefill the composer | Local state |

## Explicitly not implemented

| Capability | UI treatment | Reason |
|---|---|---|
| Stop/cancel chat generation | No Stop button | The current chat stream is request-bound; the separate durable AgentRun/cancel API is not wired to this chat UI |
| File/image/voice input | Attach affordance disabled | No upload or audio contract |
| Projects | Disabled / planned | No project endpoints |
| Agent mode / activity timeline / approvals | Planned label only | Durable AgentRun APIs exist separately, but this frontend does not consume them yet |
| Model switching / reasoning effort | Active profile is informational | No model catalog/selection or reasoning-effort endpoint |
| Skills / tools / MCP | Disabled / planned | No registry/connection/permission endpoints |
| Settings | Disabled / planned | No user settings/authentication API |
| Dark theme | Not presented as an active setting | No theme preference API or implemented theme toggle |

## Stream correctness details

- The SSE parser carries incomplete data between reads and supports LF, CRLF and CR delimiters.
- Multiple `data:` lines are joined with a newline before JSON parsing.
- Malformed and unsupported events are ignored without discarding subsequent valid events.
- The client requires a terminal `done` event; early EOF is an error.
- The assistant message is only retained as a success when non-empty output was received and the terminal event arrived.
- If an error arrives after text has streamed, the partial response remains visible alongside the error notice.

## Keyboard and visual review checklist

- `Enter`: send, unless an input method editor is composing text.
- `Shift+Enter`: newline.
- `Ctrl/Cmd+K`: open conversation search.
- `Escape`: close search or the model popover.
- Verify focus order, focus-visible outlines, modal labeling, drawer close behavior, reduced motion and 320px/390px/1440px viewports.

A manual browser review is still required; automated static tests do not establish pixel-perfect layout or actual backend integration.

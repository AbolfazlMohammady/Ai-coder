# Frontend Architecture

**Status:** CYCLE-03 theme and interaction work integrated; full build and browser verification remain unverified.  
**Target:** Windows 11 + Docker Desktop, local-first, resource-conscious.  
**Branch policy:** main only; Agent 04 CYCLE-02 integration was committed directly to `main` with owner authorization. No branch, PR, worktree or force-push was used.

## Runtime stack

- React 19 + TypeScript + Vite.
- Existing FastAPI HTTP/SSE API. No new runtime service or hosted LLM dependency is introduced.
- Existing browser `fetch`, `ReadableStream`, `TextDecoder` and Node's built-in test runner; no additional runtime dependency.

## Frontend modules

```text
frontend/src/
  App.tsx
  main.tsx
  styles.css
  styles.cycle02.css
  api/
    client.ts
    sse-parser.mjs
    sse-parser.d.mts
  hooks/
    useChatWorkspace.ts
```

- `App.tsx` owns view composition and local UI-only state (navigation, search dialog, prompt and model popover).
- `api/client.ts` owns typed HTTP calls, error normalization, and the chat streaming transport.
- `api/sse-parser.mjs` owns incremental SSE framing and is deliberately framework-independent so it can be tested using Node built-ins.
- `hooks/useChatWorkspace.ts` owns persisted workspace view state: conversations, messages, model metadata, API connection state, and stream lifecycle.
- `styles.css` remains the existing baseline stylesheet. `styles.cycle02.css` contains additive status/loading/error and reduced-motion refinements.

## Backend contracts used

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/conversations` | Conversation history |
| POST | `/api/conversations` | Create conversation (`{title}`) |
| GET | `/api/conversations/{id}/messages` | Load persisted messages |
| POST | `/api/conversations/{id}/chat` | SSE chat request (`{content}`) |
| GET | `/api/models/active` | Active model/profile and health |

SSE event contract currently consumed:

- `data: {"type":"delta","content":"..."}` — append assistant text.
- `data: {"type":"error","message":"..."}` — fail the current response.
- `data: {"type":"done"}` — terminal success marker.

The parser tolerates LF/CRLF/CR delimiters, fragmented network chunks, malformed frames, and a final event without the trailing blank line. The client treats a stream that ends without a `done` event as interrupted rather than silently successful.

## Lifecycle and error model

API connection state: `checking → connected | disconnected`.

Stream state: `idle → connecting → streaming → completed | empty | failed`.

The hook preserves already received text after a mid-stream failure and surfaces an inline error. An empty successful response is represented as `empty`, not as a blank assistant success. API model health is read from the active model endpoint; the send action is disabled unless that model is healthy and the API is connected.

The backend now exposes a separate durable AgentRun API under `/api/runs`, but this chat UI does not consume that API yet. The chat streaming endpoint used by this composer remains request-bound, so the frontend intentionally does not display a nonfunctional Stop button. File uploads, Projects, Settings, MCP and Skills remain disabled/planned rather than simulated. The active-model response's `mode` and `label` fields are used to identify `DEMO MOCK — NOT AN AI MODEL` distinctly from a real local model.

## Resource constraints

- No new service, worker, database, inference engine, background poller or model weights are added.
- Model status and conversation history are fetched on initial page load and on explicit retry/refresh.
- The UI does not auto-download or load a model.
- No new npm dependency is introduced for the streaming parser or tests.

## Accessibility and responsive behavior

- Existing 760px and 420px breakpoints are retained.
- CYCLE-02 adds responsive layout for API banners and stream-status messages.
- Search remains available via Ctrl/Cmd+K; Escape closes the search/model popover.
- Enter sends except during IME composition; Shift+Enter inserts a newline.
- Focus-visible behavior and reduced-motion rules remain in the base styles, with reduced-motion treatment extended for new status controls.
- Planned capabilities are native disabled buttons with explanatory titles.

## Verification status

The Node unit/contract tests under `tests/frontend/` were executed in the patch workspace. The Vite/TypeScript build and browser checks were not run because a full local clone and dependency installation were unavailable in this environment. See `AGENTS/AGENT-04.md` for exact evidence and limitations.


## CYCLE-03 appearance and interaction architecture

- Theme preference is a UI-only setting with three explicit values: `light`, `dark`, and `system`.
- `frontend/src/theme-preference.mjs` contains pure normalization, system resolution and storage-read helpers; it has no React or browser dependency and is covered by Node tests.
- `frontend/src/hooks/useThemePreference.ts` owns the React preference, listens to `prefers-color-scheme` only while System is selected, persists the user selection in localStorage and applies the resolved theme to `document.documentElement`.
- `frontend/index.html` runs a preference bootstrap before the React root is mounted to avoid a light-to-dark flash on reload.
- `frontend/src/styles.css` is tokenized with semantic surface, text, border, accent, state, overlay and shadow variables; `[data-theme="dark"]` overrides those variables for every existing screen.
- Theme preference is browser-local. It does not depend on authentication, user settings APIs, Redis, or a backend preference endpoint.
- Unimplemented destinations (Projects, Skills/MCP, file uploads and Agent Mode) are not shown as clickable primary controls.

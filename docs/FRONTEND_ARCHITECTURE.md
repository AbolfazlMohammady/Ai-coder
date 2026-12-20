# Frontend Architecture

**Status:** Implemented frontend shell and current API integration; advanced workspace capabilities remain planned.  
**Date:** 2026-12-20

## Goals

- Keep the application chat-first and calm, with interaction quality inspired by modern AI workspaces without reproducing proprietary assets or branding.
- Keep the frontend a typed React 19 + TypeScript application built with Vite.
- Treat the FastAPI API as the source of truth. Do not invent capabilities at the UI layer.
- Keep layout, navigation, conversation state, model status and presentation concerns separate enough to evolve without a framework migration.
- Preserve English LTR today while keeping components and layout tokens compatible with a future locale/RTL provider.

## Current structure

```
frontend/
  src/
    App.tsx       # Current application shell, chat state and API orchestration
    main.tsx      # React entry point and global stylesheet
    styles.css    # Design tokens, layout, responsive and interaction styles
```

This is intentionally a small foundation. Extract components/hooks into dedicated modules when the corresponding domain contracts (projects, agent runs, attachments, settings) exist. Avoid creating abstractions for non-existent APIs.

## Runtime boundaries

- `VITE_API_URL` controls the FastAPI origin; an empty value uses same-origin proxying.
- `GET /api/conversations` lists persisted conversations.
- `POST /api/conversations` creates a conversation.
- `GET /api/conversations/{id}/messages` loads its messages.
- `POST /api/conversations/{id}/chat` streams Server-Sent Events using `data: {type:"delta",content:string}`, `data: {type:"error",message:string}`, and `data: {type:"done"}`.
- `GET /api/models/active` reports the configured inference backend/model and endpoint health.
- The frontend does not choose a model yet. It displays the active model/profile reported by the backend.

## State ownership

- Conversation list, active conversation, messages, prompt and streaming status are view state.
- Persisted messages and conversation metadata remain backend-owned.
- Active model metadata is fetched from the backend and is informational.
- Search currently filters the loaded conversation list in the browser. It is not a server-side full-text search.
- No client-side fake agent events or fabricated tool execution states are used.

## Error and stream behavior

- API list/read/create failures are surfaced rather than silently pretending data exists.
- Streaming errors are shown in a dismissible inline alert.
- Stream deltas append to one assistant message while preserving prior messages.
- Enter sends; Shift+Enter inserts a newline; IME composition is respected.
- The current backend stream has no cancellation endpoint. The UI therefore does not present a non-functional stop button.
- Empty assistant streams are not retained as successful visible messages after a stream failure.

## Accessibility and responsive behavior

- Navigation and dialogs have accessible labels.
- Disabled capabilities use native disabled buttons and an explicit planned label.
- Focus-visible outlines are present for keyboard users.
- Search dialog closes on Escape or backdrop click.
- Sidebar becomes a dismissible mobile drawer below 760px.
- Reduced-motion preferences are respected.

## Extension points

Future work should introduce typed domains and dedicated components for:
- authenticated workspaces and project selection;
- model catalog and model-profile switching;
- agent-run timeline, approvals, cancellation and replay;
- file upload/preview and multimodal message parts;
- skills, MCP servers, tools and integration permissions;
- user preferences, locale and RTL;
- memory inspection and governance.

Each feature should be enabled only after a stable backend contract, authorization boundary and tests exist.

# AI-Coder

A self-hostable AI workspace prototype: React + TypeScript frontend, FastAPI backend, PostgreSQL persistence, and an OpenAI-compatible streaming model gateway.

> This is the first runnable foundation, not a frontier model trained from scratch. Configure a hosted or self-hosted model endpoint in `.env`.

## Quick start (Docker)

Requirements: Docker Engine/Desktop with the Compose plugin.

```bash
# Windows PowerShell:
Copy-Item .env.example .env

# macOS / Linux:
cp .env.example .env
```

Edit `.env` and set `LLM_API_KEY` and `LLM_MODEL`. Change the local database password before using this beyond a throwaway development machine. Then run:

```bash
docker compose up --build -d
docker compose ps
docker compose logs -f api
```

Open **http://localhost:8080**.

Stop with `docker compose down`. To erase local database data intentionally, run `docker compose down -v`.

## Configuration

| Variable | Purpose | Default |
|---|---|---|
| `LLM_API_KEY` | Model provider API key | empty |
| `LLM_BASE_URL` | OpenAI-compatible API base URL | OpenAI |
| `LLM_MODEL` | Model identifier accepted by provider | `gpt-4.1-mini` |
| `DATABASE_URL` | Async PostgreSQL connection string | Compose service |
| `WEB_PORT` | Host port for the web app | `8080` |
| `CORS_ORIGINS` | Allowed browser origins | localhost Vite |

The model API key is never committed. Without a configured provider key, the chat endpoint returns a clear configuration error in the stream.

## Local development

Backend:

```bash
cd backend
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Frontend:

```bash
cd frontend
npm install
npm run dev
```

For local development, set `DATABASE_URL` to a reachable PostgreSQL instance and `VITE_API_URL=http://localhost:8000` in the frontend environment.

## Current capabilities

- Chat-first responsive interface.
- Persistent conversations and messages in PostgreSQL.
- OpenAI-compatible streaming chat provider.
- Docker Compose startup for web, API, and database.
- Liveness/readiness endpoints.

## Not implemented yet

Authentication/workspaces, file and image uploads, MCP/plugin registry, skills marketplace, long-term memory, coding workspace/sandbox, browser automation, model routing, migrations, and production hardening are later milestones. Do not expose this prototype publicly without adding authentication, secret management, rate limiting, and sandbox isolation.

## Project direction

Read [docs/PROJECT_CONTEXT.md](docs/PROJECT_CONTEXT.md) before making architectural changes.

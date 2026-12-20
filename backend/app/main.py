import asyncio
from contextlib import asynccontextmanager, suppress

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.agent_worker import AgentWorker
from app.config import settings
from app.db import engine
from app.routers.conversations import router as conversations_router
from app.routers.models import router as models_router
from app.routers.runs import router as runs_router


@asynccontextmanager
async def lifespan(_: FastAPI):
    worker = None
    worker_task = None
    if settings.agent_worker_enabled:
        worker = AgentWorker()
        worker_task = asyncio.create_task(worker.run_forever(), name="agent-run-worker")
    try:
        yield
    finally:
        if worker is not None and worker_task is not None:
            worker.stop()
            worker_task.cancel()
            with suppress(asyncio.CancelledError):
                await worker_task
        await engine.dispose()


app = FastAPI(title=settings.app_name, version="0.3.0", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(conversations_router)
app.include_router(models_router)
app.include_router(runs_router)


@app.get("/health/live", tags=["health"])
async def live():
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
async def ready():
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return {"status": "ready"}

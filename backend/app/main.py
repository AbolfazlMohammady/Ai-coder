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
from app.routers.jobs import router as jobs_router
from app.routers.knowledge import router as knowledge_router
from app.jobs.dispatcher import OutboxDispatcher
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.responses import Response
from time import perf_counter
from app.jobs.metrics import HTTP_DURATION, HTTP_REQUESTS


@asynccontextmanager
async def lifespan(_: FastAPI):
    worker = None
    worker_task = None
    dispatcher = None
    dispatcher_task = None
    if settings.agent_worker_enabled:
        worker = AgentWorker()
        worker_task = asyncio.create_task(worker.run_forever(), name="agent-run-worker")
    if settings.background_dispatcher_enabled:
        dispatcher = OutboxDispatcher()
        dispatcher_task = asyncio.create_task(dispatcher.run_forever(), name="background-outbox-dispatcher")
    try:
        yield
    finally:
        if worker is not None and worker_task is not None:
            worker.stop()
            worker_task.cancel()
            with suppress(asyncio.CancelledError):
                await worker_task
        if dispatcher is not None and dispatcher_task is not None:
            dispatcher.stop()
            dispatcher_task.cancel()
            with suppress(asyncio.CancelledError):
                await dispatcher_task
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
app.include_router(jobs_router)
app.include_router(knowledge_router)


@app.middleware("http")
async def observe_http_request(request, call_next):
    started = perf_counter()
    status_code = 500
    try:
        response = await call_next(request)
        status_code = response.status_code
        return response
    finally:
        route = request.scope.get("route")
        route_template = getattr(route, "path", "unmatched")
        HTTP_DURATION.labels(method=request.method, route=route_template).observe(perf_counter() - started)
        HTTP_REQUESTS.labels(method=request.method, route=route_template, status_class=f"{status_code // 100}xx").inc()

@app.get("/metrics", include_in_schema=False)
async def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)

@app.get("/health/background", tags=["health"])
async def background_health():
    return {"dispatcher_enabled": settings.background_dispatcher_enabled,
            "broker": "configured" if settings.background_dispatcher_enabled else "disabled",
            "worker_health": "not_probed"}

@app.get("/health/live", tags=["health"])
async def live():
    return {"status": "ok"}


@app.get("/health/ready", tags=["health"])
async def ready():
    async with engine.connect() as connection:
        await connection.execute(text("SELECT 1"))
    return {"status": "ready"}

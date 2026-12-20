"""Celery execution wrapper; A5 owns and registers the Knowledge handler."""
import asyncio
import importlib
import json
import logging
import re
from datetime import UTC, datetime
from time import perf_counter
from uuid import UUID
from celery import Task
from sqlalchemy import select
from app.db import SessionLocal
from app.jobs.celery_app import celery_app
from app.jobs.metrics import BACKGROUND_JOB_DURATION, BACKGROUND_JOB_OUTCOMES
from app.jobs.models import BackgroundJob
from app.jobs.registry import PermanentJobError, RetryableJobError, get_handler

logger = logging.getLogger(__name__)
TERMINAL = frozenset({"succeeded", "failed", "expired"})
ERROR_CODE_RE = re.compile(r"^[a-z0-9_]{1,80}$")
MAX_RESULT_BYTES = 16 * 1024

def safe_error_code(value: str) -> str:
    return value if ERROR_CODE_RE.fullmatch(value) else "handler_error"

async def _run_job(job_id: UUID) -> str:
    async with SessionLocal() as session:
        async with session.begin():
            job = await session.scalar(select(BackgroundJob).where(
                BackgroundJob.id == job_id).with_for_update())
            if job is None or job.status in TERMINAL:
                return "ignored"
            now = datetime.now(UTC)
            if job.deadline_at is not None and job.deadline_at <= now:
                job.status, job.error_code = "expired", "deadline_exceeded"
                job.error_message = "The background job deadline expired."
                job.completed_at = now
                return "expired"
            job.status = "running"
            job.attempts += 1
            job.started_at = job.started_at or now
            job.updated_at = now
            task_name, payload = job.task_name, dict(job.payload)

    if task_name == "knowledge.ingest":
        importlib.import_module("app.knowledge.tasks")
    handler = get_handler(task_name)
    if handler is None:
        raise PermanentJobError("handler_unavailable")
    try:
        result = await handler(payload, str(job_id))
    except (PermanentJobError, RetryableJobError):
        raise
    except Exception as exc:
        logger.warning("Background handler failed (%s)", type(exc).__name__)
        raise RetryableJobError("handler_unexpected_error") from exc

    if result is None:
        result = {}
    if not isinstance(result, dict):
        raise PermanentJobError("invalid_handler_result")
    try:
        encoded = json.dumps(result, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    except (TypeError, ValueError) as exc:
        raise PermanentJobError("invalid_handler_result") from exc
    if len(encoded.encode("utf-8")) > MAX_RESULT_BYTES:
        raise PermanentJobError("result_too_large")

    async with SessionLocal() as session:
        async with session.begin():
            job = await session.scalar(select(BackgroundJob).where(
                BackgroundJob.id == job_id).with_for_update())
            if job is None or job.status in TERMINAL:
                return "ignored"
            job.status = "succeeded"
            job.result = result
            job.error_code = job.error_message = None
            job.completed_at = job.updated_at = datetime.now(UTC)
    return "succeeded"

async def _mark_retrying(job_id: UUID, code: str) -> None:
    async with SessionLocal() as session:
        async with session.begin():
            job = await session.scalar(select(BackgroundJob).where(
                BackgroundJob.id == job_id).with_for_update())
            if job is None or job.status in TERMINAL:
                return
            if job.attempts >= job.max_attempts:
                job.status, job.error_code = "failed", "retry_exhausted"
                job.error_message = "The background job exhausted its retry budget."
                job.completed_at = datetime.now(UTC)
            else:
                job.status, job.error_code = "retrying", safe_error_code(code)
                job.error_message = "A temporary error occurred; the job will be retried."
            job.updated_at = datetime.now(UTC)

async def _mark_failed(job_id: UUID, code: str, message: str) -> None:
    async with SessionLocal() as session:
        async with session.begin():
            job = await session.scalar(select(BackgroundJob).where(
                BackgroundJob.id == job_id).with_for_update())
            if job is None or job.status in TERMINAL:
                return
            job.status, job.error_code = "failed", safe_error_code(code)
            job.error_message = message[:500]
            job.completed_at = job.updated_at = datetime.now(UTC)

@celery_app.task(bind=True, name="app.jobs.tasks.execute_job", acks_late=True,
    reject_on_worker_lost=True, max_retries=3, soft_time_limit=240, time_limit=300)
def execute_job(self: Task, job_id: str) -> None:
    started = perf_counter()
    task_name = "knowledge.ingest"
    outcome = "failed"
    try:
        outcome = asyncio.run(_run_job(UUID(job_id)))
    except RetryableJobError as exc:
        asyncio.run(_mark_retrying(UUID(job_id), exc.code))
        outcome = "retrying"
        raise self.retry(exc=exc, countdown=min(60, 2 ** self.request.retries + self.request.retries))
    except PermanentJobError as exc:
        asyncio.run(_mark_failed(UUID(job_id), exc.code, exc.public_message))
    except Exception:
        logger.exception("Background job wrapper failed.")
        asyncio.run(_mark_failed(UUID(job_id), "worker_error", "The background job failed."))
    finally:
        BACKGROUND_JOB_OUTCOMES.labels(task_name, outcome).inc()
        BACKGROUND_JOB_DURATION.labels(task_name).observe(perf_counter() - started)

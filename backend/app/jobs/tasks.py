"""Celery execution wrapper; A5 owns and registers the Knowledge handler."""
import asyncio
import importlib
import logging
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

async def _run_job(job_id: UUID) -> str:
    async with SessionLocal() as session:
        async with session.begin():
            job = await session.scalar(select(BackgroundJob).where(BackgroundJob.id == job_id).with_for_update())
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

    async with SessionLocal() as session:
        async with session.begin():
            job = await session.scalar(select(BackgroundJob).where(BackgroundJob.id == job_id).with_for_update())
            if job is None or job.status in TERMINAL:
                return "ignored"
            job.status = "succeeded"
            job.result = result if isinstance(result, dict) else {}
            job.error_code = job.error_message = None
            job.completed_at = job.updated_at = datetime.now(UTC)
    return "succeeded"

async def _mark_retrying(job_id: UUID, code: str) -> None:
    async with SessionLocal() as session:
        async with session.begin():
            job = await session.scalar(select(BackgroundJob).where(BackgroundJob.id == job_id).with_for_update())
            if job is None or job.status in TERMINAL:
                return
            if job.attempts >= job.max_attempts:
                job.status, job.error_code = "failed", "retry_exhausted"
                job.error_message = "The background job exhausted its retry budget."
                job.completed_at = datetime.now(UTC)
            else:
                job.status, job.error_code = "retrying", code[:80]
                job.error_message = "A temporary error occurred; the job will be retried."
            job.updated_at = datetime.now(UTC)

async def _mark_failed(job_id: UUID, code: str, message: str) -> None:
    async with SessionLocal() as session:
        async with session.begin():
            job = await session.scalar(select(BackgroundJob).where(BackgroundJob.id == job_id).with_for_update())
            if job is None or job.status in TERMINAL:
                return
            job.status, job.error_code = "failed", code[:80]
            job.error_message = message[:500]
            job.completed_at = job.updated_at = datetime.now(UTC)

@celery_app.task(bind=True, name="app.jobs.tasks.execute_job", acks_late=True,
    reject_on_worker_lost=True, max_retries=3, soft_time_limit=240, time_limit=300)
def execute_job(self: Task, job_id: str) -> None:
    started = perf_counter()
    task_name = "knowledge.ingest"
    outcome, error_code = "failed", "worker_error"
    try:
        outcome = asyncio.run(_run_job(UUID(job_id)))
        error_code = "none"
    except RetryableJobError as exc:
        error_code = exc.code[:80]
        asyncio.run(_mark_retrying(UUID(job_id), error_code))
        outcome = "retrying"
        raise self.retry(exc=exc, countdown=min(60, 2 ** self.request.retries + self.request.retries))
    except PermanentJobError as exc:
        error_code = exc.code[:80]
        asyncio.run(_mark_failed(UUID(job_id), exc.code, exc.public_message))
    except Exception:
        logger.exception("Background job wrapper failed.")
        asyncio.run(_mark_failed(UUID(job_id), "worker_error", "The background job failed."))
    finally:
        BACKGROUND_JOB_OUTCOMES.labels(task_name, outcome, error_code).inc()
        BACKGROUND_JOB_DURATION.labels(task_name).observe(perf_counter() - started)

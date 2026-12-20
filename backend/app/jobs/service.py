"""Transactional job submission and status queries."""
from datetime import UTC, datetime
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from app.jobs.contracts import DEFAULT_MAX_ATTEMPTS, JobSubmission, default_deadline, payload_digest
from app.jobs.models import BackgroundJob, OutboxMessage

class IdempotencyConflict(ValueError):
    pass

async def enqueue_job(session: AsyncSession, request: JobSubmission) -> BackgroundJob:
    digest = payload_digest(request.task_name, request.payload)
    existing = await session.scalar(select(BackgroundJob).where(
        BackgroundJob.task_name == request.task_name,
        BackgroundJob.idempotency_key == request.idempotency_key))
    if existing is not None:
        if existing.payload_digest != digest:
            raise IdempotencyConflict("Idempotency key was reused with a different task payload.")
        return existing
    now = datetime.now(UTC)
    job = BackgroundJob(task_name=request.task_name, status="queued", payload=request.payload,
        payload_digest=digest, idempotency_key=request.idempotency_key,
        max_attempts=DEFAULT_MAX_ATTEMPTS, available_at=now, deadline_at=default_deadline())
    session.add(job)
    try:
        await session.flush()
        session.add(OutboxMessage(job_id=job.id, available_at=now))
        await session.flush()
    except IntegrityError:
        await session.rollback()
        existing = await session.scalar(select(BackgroundJob).where(
            BackgroundJob.task_name == request.task_name,
            BackgroundJob.idempotency_key == request.idempotency_key))
        if existing is None:
            raise
        if existing.payload_digest != digest:
            raise IdempotencyConflict("Idempotency key was reused with a different task payload.")
        return existing
    return job

async def get_job(session: AsyncSession, job_id):
    return await session.get(BackgroundJob, job_id)

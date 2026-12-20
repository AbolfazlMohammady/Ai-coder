"""Restart-safe PostgreSQL outbox dispatcher for optional Celery workers."""
import asyncio
import logging
from datetime import UTC, datetime, timedelta
from sqlalchemy import func, select
from app.config import settings
from app.db import SessionLocal
from app.jobs.celery_app import celery_app
from app.jobs.metrics import OUTBOX_PENDING
from app.jobs.models import OutboxMessage

logger = logging.getLogger(__name__)

class OutboxDispatcher:
    def __init__(self):
        self._stop = asyncio.Event()
    def stop(self):
        self._stop.set()
    async def run_forever(self):
        while not self._stop.is_set():
            try:
                sent = await self.dispatch_batch()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Outbox dispatcher iteration failed")
                sent = 0
            if not sent:
                try:
                    await asyncio.wait_for(self._stop.wait(), timeout=settings.outbox_poll_seconds)
                except TimeoutError:
                    pass
    async def dispatch_batch(self, limit: int = 20) -> int:
        now = datetime.now(UTC)
        async with SessionLocal() as session:
            async with session.begin():
                rows = await session.scalars(select(OutboxMessage).where(
                    OutboxMessage.published_at.is_(None), OutboxMessage.available_at <= now,
                    (OutboxMessage.locked_until.is_(None) | (OutboxMessage.locked_until < now)),
                ).order_by(OutboxMessage.created_at, OutboxMessage.id)
                    .limit(limit).with_for_update(skip_locked=True))
                claimed = []
                for row in rows:
                    row.locked_until = now + timedelta(seconds=60)
                    row.attempts += 1
                    claimed.append((row.id, row.job_id, row.attempts))
        sent = 0
        for outbox_id, job_id, attempts in claimed:
            try:
                await asyncio.to_thread(celery_app.send_task, "app.jobs.tasks.execute_job",
                    args=[str(job_id)], task_id=str(job_id), queue="knowledge")
            except Exception as exc:
                logger.warning("Outbox publish failed (%s)", type(exc).__name__)
                async with SessionLocal() as session:
                    async with session.begin():
                        row = await session.get(OutboxMessage, outbox_id, with_for_update=True)
                        if row is not None and row.published_at is None:
                            row.locked_until = None
                            row.available_at = datetime.now(UTC) + timedelta(seconds=min(300, 2 ** min(attempts, 8)))
                            row.last_error_code = "broker_unavailable"
                continue
            async with SessionLocal() as session:
                async with session.begin():
                    row = await session.get(OutboxMessage, outbox_id, with_for_update=True)
                    if row is not None and row.published_at is None:
                        row.published_at = datetime.now(UTC)
                        row.locked_until = None
                        row.last_error_code = None
            sent += 1
        async with SessionLocal() as session:
            pending = await session.scalar(select(func.count()).select_from(OutboxMessage).where(
                OutboxMessage.published_at.is_(None)))
        OUTBOX_PENDING.set(pending or 0)
        return sent

import asyncio
from sqlalchemy import select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from app.jobs.contracts import JobSubmission
from app.jobs.models import BackgroundJob, OutboxMessage
from app.jobs.service import IdempotencyConflict, enqueue_job

def test_enqueue_persists_job_and_outbox_atomically_and_is_idempotent():
    async def scenario():
        engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with engine.begin() as connection:
            await connection.run_sync(BackgroundJob.metadata.create_all)
        session_factory = async_sessionmaker(engine, expire_on_commit=False)
        async with session_factory() as session:
            req = JobSubmission(task_name="knowledge.ingest",
                payload={"source_id":"00000000-0000-0000-0000-000000000001"},
                idempotency_key="knowledge-test-0001")
            job = await enqueue_job(session, req)
            await session.commit()
            assert await session.scalar(select(OutboxMessage).where(OutboxMessage.job_id == job.id))
            duplicate = await enqueue_job(session, req)
            assert duplicate.id == job.id
            await session.commit()
            assert len((await session.scalars(select(BackgroundJob))).all()) == 1
            try:
                await enqueue_job(session, JobSubmission(task_name="knowledge.ingest",
                    payload={"source_id":"different"}, idempotency_key="knowledge-test-0001"))
            except IdempotencyConflict:
                pass
            else:
                raise AssertionError("Mismatched idempotency payload was accepted.")
        await engine.dispose()
    asyncio.run(scenario())

"""Local-only durable background job API; authentication is not implemented."""
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_session
from app.jobs.contracts import JobOut, JobSubmission
from app.jobs.service import IdempotencyConflict, enqueue_job, get_job

router = APIRouter(prefix="/api/v1/jobs", tags=["background-jobs"])

@router.post("", response_model=JobOut, status_code=202)
async def submit_job(request: JobSubmission, session: AsyncSession = Depends(get_session)):
    try:
        job = await enqueue_job(session, request)
        await session.commit()
        await session.refresh(job)
        return job
    except IdempotencyConflict as exc:
        await session.rollback()
        raise HTTPException(status_code=409, detail=str(exc)) from exc

@router.get("/{job_id}", response_model=JobOut)
async def read_job(job_id: UUID, session: AsyncSession = Depends(get_session)):
    job = await get_job(session, job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Job not found")
    return job

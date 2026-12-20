"""Durable agent run submission, status, event replay and cancellation APIs."""
from uuid import UUID

from fastapi import APIRouter, Depends, Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_models import AgentRun, RunEvent
from app.agent_runtime import InvalidRunTransition, append_event, request_cancel
from app.agent_tools import ToolValidationError, validate_tool_input
from app.db import get_session
from app.schemas_runs import RunCreate, RunEventOut, RunOut

router = APIRouter(prefix="/api/v1/runs", tags=["agent-runs"])


@router.post("", response_model=RunOut, status_code=202)
async def create_run(
    payload: RunCreate,
    idempotency_key: str = Header(alias="Idempotency-Key", min_length=8, max_length=128),
    session: AsyncSession = Depends(get_session),
):
    try:
        validated = validate_tool_input(payload.tool_name, payload.tool_input)
    except ToolValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    existing = await session.scalar(
        select(AgentRun).where(AgentRun.idempotency_key == idempotency_key)
    )
    if existing is not None:
        return existing

    run = AgentRun(
        goal=payload.goal,
        tool_name=payload.tool_name,
        tool_input=validated.model_dump(mode="json"),
        idempotency_key=idempotency_key,
        status="queued",
    )
    session.add(run)
    try:
        await session.flush()
        await append_event(session, run, "run.queued", {"status": "queued"})
        await session.commit()
    except IntegrityError:
        await session.rollback()
        existing = await session.scalar(
            select(AgentRun).where(AgentRun.idempotency_key == idempotency_key)
        )
        if existing is None:
            raise
        return existing
    await session.refresh(run)
    return run


@router.get("/{run_id}", response_model=RunOut)
async def get_run(run_id: UUID, session: AsyncSession = Depends(get_session)):
    run = await session.get(AgentRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    return run


@router.get("/{run_id}/events", response_model=list[RunEventOut])
async def replay_events(
    run_id: UUID,
    after: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
    session: AsyncSession = Depends(get_session),
):
    if await session.get(AgentRun, run_id) is None:
        raise HTTPException(status_code=404, detail="Run not found")
    events = await session.scalars(
        select(RunEvent)
        .where(RunEvent.run_id == run_id, RunEvent.sequence > after)
        .order_by(RunEvent.sequence)
        .limit(limit)
    )
    return events.all()


@router.post("/{run_id}/cancel", response_model=RunOut)
async def cancel_run(run_id: UUID, session: AsyncSession = Depends(get_session)):
    try:
        run = await request_cancel(session, run_id)
    except InvalidRunTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if run is None:
        raise HTTPException(status_code=404, detail="Run not found")
    await session.commit()
    await session.refresh(run)
    return run

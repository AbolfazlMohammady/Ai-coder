"""Persistence helpers and state transitions for durable agent runs."""
import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.agent_models import AgentRun, RunCheckpoint, RunEvent

TERMINAL_STATES = frozenset({"completed", "failed", "cancelled"})
ALLOWED_TRANSITIONS = {
    "queued": {"planning", "cancelled", "failed"},
    "planning": {"running", "cancelled", "failed"},
    "running": {"verifying", "cancelled", "failed"},
    "verifying": {"completed", "cancelled", "failed"},
    "completed": set(),
    "failed": set(),
    "cancelled": set(),
}


class InvalidRunTransition(ValueError):
    pass


def utcnow() -> datetime:
    return datetime.now(UTC)


async def append_event(
    session: AsyncSession, run: AgentRun, event_type: str, payload: dict | None = None
) -> RunEvent:
    """Allocate event sequence under the caller's row lock and transaction."""
    run.next_event_sequence += 1
    event = RunEvent(
        run_id=run.id,
        sequence=run.next_event_sequence,
        event_type=event_type,
        payload=payload or {},
    )
    session.add(event)
    return event


async def transition(
    session: AsyncSession, run: AgentRun, next_status: str, event_type: str, payload: dict | None = None
) -> None:
    if next_status not in ALLOWED_TRANSITIONS.get(run.status, set()):
        raise InvalidRunTransition(f"Cannot transition run from {run.status} to {next_status}.")
    run.status = next_status
    run.status_version += 1
    run.updated_at = utcnow()
    if next_status == "running" and run.started_at is None:
        run.started_at = utcnow()
    if next_status in TERMINAL_STATES:
        run.completed_at = utcnow()
        run.lease_owner = None
        run.lease_expires_at = None
    await append_event(
        session, run, event_type, {"status": next_status, **(payload or {})}
    )


async def request_cancel(session: AsyncSession, run_id: uuid.UUID) -> AgentRun | None:
    run = await session.scalar(select(AgentRun).where(AgentRun.id == run_id).with_for_update())
    if run is None:
        return None
    if run.status in TERMINAL_STATES:
        raise InvalidRunTransition("A terminal run cannot be cancelled.")
    if run.cancel_requested_at is None:
        run.cancel_requested_at = utcnow()
        run.status_version += 1
        await append_event(session, run, "run.cancel_requested")
    return run


async def save_checkpoint(
    session: AsyncSession, run: AgentRun, kind: str, state: dict
) -> RunCheckpoint:
    checkpoint = RunCheckpoint(
        run_id=run.id,
        sequence=run.next_event_sequence,
        kind=kind,
        schema_version=1,
        state=state,
    )
    session.add(checkpoint)
    await append_event(session, run, "checkpoint.created", {"kind": kind})
    return checkpoint


async def claim_next_run(session: AsyncSession, worker_id: str, lease_seconds: int) -> AgentRun | None:
    now = utcnow()
    query = (
        select(AgentRun)
        .where(
            (AgentRun.status == "queued")
            | (
                (AgentRun.status.in_({"planning", "running", "verifying"}))
                & (AgentRun.lease_expires_at.is_not(None))
                & (AgentRun.lease_expires_at < now)
            )
        )
        .order_by(AgentRun.created_at, AgentRun.id)
        .limit(1)
        .with_for_update(skip_locked=True)
    )
    run = await session.scalar(query)
    if run is None:
        return None
    recovered = run.status != "queued"
    run.lease_owner = worker_id
    run.lease_expires_at = now + timedelta(seconds=lease_seconds)
    run.updated_at = now
    if run.status == "queued":
        await transition(session, run, "planning", "run.started")
    else:
        await append_event(session, run, "run.recovered", {"previous_status": run.status})
    if recovered:
        # Resume is deliberately limited to the deterministic, idempotent built-in tool.
        run.status = "planning"
        run.status_version += 1
    return run

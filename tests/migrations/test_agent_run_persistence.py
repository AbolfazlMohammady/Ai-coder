from sqlalchemy import create_engine, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.agent_models import AgentRun, RunCheckpoint, RunEvent


def create_runtime_tables(engine):
    AgentRun.metadata.create_all(
        engine,
        tables=[AgentRun.__table__, RunEvent.__table__, RunCheckpoint.__table__],
    )


def test_agent_run_events_and_checkpoint_persist_with_ordered_sequences():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    create_runtime_tables(engine)
    with Session(engine) as session:
        run = AgentRun(
            goal="Add two values",
            tool_name="math.add",
            tool_input={"a": 10, "b": 32},
            request_digest="d" * 64,
            idempotency_key="test-key-0001",
            status="queued",
        )
        session.add(run)
        session.flush()
        session.add_all(
            [
                RunEvent(run_id=run.id, sequence=1, event_type="run.queued", payload={}),
                RunEvent(run_id=run.id, sequence=2, event_type="run.started", payload={}),
                RunCheckpoint(
                    run_id=run.id,
                    sequence=2,
                    kind="initial",
                    schema_version=1,
                    state={"phase": "planning"},
                ),
            ]
        )
        session.commit()
        events = session.scalars(
            select(RunEvent).where(RunEvent.run_id == run.id).order_by(RunEvent.sequence)
        ).all()
        assert [event.sequence for event in events] == [1, 2]
        checkpoint = session.scalar(
            select(RunCheckpoint).where(RunCheckpoint.run_id == run.id)
        )
        assert checkpoint is not None and checkpoint.state == {"phase": "planning"}


def test_idempotency_key_is_unique():
    engine = create_engine("sqlite+pysqlite:///:memory:")
    create_runtime_tables(engine)
    with Session(engine) as session:
        values = {
            "goal": "Test idempotency",
            "tool_name": "math.add",
            "tool_input": {"a": 1, "b": 2},
            "request_digest": "a" * 64,
            "idempotency_key": "same-key-0001",
            "status": "queued",
        }
        session.add(AgentRun(**values))
        session.commit()
        session.add(AgentRun(**values))
        try:
            session.commit()
        except IntegrityError:
            session.rollback()
        else:
            raise AssertionError("Duplicate idempotency key was accepted.")

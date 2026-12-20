"""Single lightweight DB-polled worker; not tied to an HTTP request."""
import asyncio
import logging
import uuid

from sqlalchemy import select

from app.agent_models import AgentRun
from app.agent_runtime import append_event, claim_next_run, lock_run, save_checkpoint, transition
from app.agent_tools import invoke_tool
from app.config import settings
from app.db import SessionLocal

logger = logging.getLogger(__name__)


class AgentWorker:
    def __init__(self) -> None:
        self.worker_id = str(uuid.uuid4())
        self._stop = asyncio.Event()
        self._active_task: asyncio.Task | None = None

    async def run_forever(self) -> None:
        while not self._stop.is_set():
            try:
                processed = await self.process_one()
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.exception("Agent worker iteration failed")
                processed = False
            if not processed:
                try:
                    await asyncio.wait_for(self._stop.wait(), timeout=settings.agent_worker_poll_seconds)
                except TimeoutError:
                    pass

    def stop(self) -> None:
        self._stop.set()

    async def process_one(self) -> bool:
        async with SessionLocal() as session:
            async with session.begin():
                run = await claim_next_run(session, self.worker_id, settings.agent_worker_lease_seconds)
                if run is None:
                    return False
                run_id = run.id
        self._active_task = asyncio.create_task(self._execute(run_id))
        try:
            await self._active_task
        except asyncio.CancelledError:
            await self._persist_interrupted(run_id)
            raise
        finally:
            self._active_task = None
        return True

    async def _persist_interrupted(self, run_id: uuid.UUID) -> None:
        async with SessionLocal() as session:
            async with session.begin():
                run = await lock_run(session, run_id)
                if run is None or run.lease_owner != self.worker_id or run.status in {
                    "completed", "failed", "cancelled"
                }:
                    return
                run.error_code = "worker_interrupted"
                run.error_message = "Worker stopped during execution; recovery is available after lease expiry."
                await append_event(session, run, "run.interrupted", {"recoverable_after_lease": True})

    async def _execute(self, run_id: uuid.UUID) -> None:
        async with SessionLocal() as session:
            async with session.begin():
                run = await lock_run(session, run_id)
                if run is None or run.lease_owner != self.worker_id:
                    return
                if run.cancel_requested_at is not None:
                    await transition(session, run, "cancelled", "run.cancelled")
                    return
                if run.status != "running":
                    await transition(session, run, "running", "run.status_changed")
                await append_event(session, run, "tool.started", {"tool": run.tool_name})
                tool_name, tool_input = run.tool_name, dict(run.tool_input)

        try:
            result = await asyncio.wait_for(invoke_tool(tool_name, tool_input), timeout=5.0)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            async with SessionLocal() as session:
                async with session.begin():
                    run = await lock_run(session, run_id)
                    if run is not None and run.lease_owner == self.worker_id and run.status not in {
                        "completed", "failed", "cancelled"
                    }:
                        if run.cancel_requested_at is not None:
                            await transition(session, run, "cancelled", "run.cancelled")
                        else:
                            run.error_code = "tool_execution_failed"
                            run.error_message = "The registered tool execution failed."
                            await transition(session, run, "failed", "run.failed", {"code": run.error_code})
            logger.warning("Run %s tool failed: %s", run_id, type(exc).__name__)
            return

        async with SessionLocal() as session:
            async with session.begin():
                run = await lock_run(session, run_id)
                if run is None or run.lease_owner != self.worker_id or run.status in {
                    "completed", "failed", "cancelled"
                }:
                    return
                if run.cancel_requested_at is not None:
                    await transition(session, run, "cancelled", "run.cancelled")
                    return
                run.result = result
                await append_event(session, run, "tool.completed", {"tool": tool_name, "result": result})
                await transition(session, run, "verifying", "verification.started")
                await save_checkpoint(session, run, "tool_result", {"tool": tool_name, "result": result})
                run.final_answer = f"Tool {tool_name} completed successfully."
                if run.cancel_requested_at is not None:
                    await transition(session, run, "cancelled", "run.cancelled")
                else:
                    await transition(session, run, "completed", "run.completed", {"result": result})

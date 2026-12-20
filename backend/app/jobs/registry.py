"""Domain-owned asynchronous handler registry."""
from collections.abc import Awaitable, Callable
from typing import Any

JobHandler = Callable[[dict[str, Any], str], Awaitable[dict[str, Any] | None]]
_HANDLERS: dict[str, JobHandler] = {}

class PermanentJobError(Exception):
    def __init__(self, code: str, public_message: str = "The background job could not be completed."):
        super().__init__(public_message)
        self.code = code
        self.public_message = public_message

class RetryableJobError(Exception):
    def __init__(self, code: str = "temporary_unavailable"):
        super().__init__(code)
        self.code = code

def register_handler(task_name: str, handler: JobHandler) -> None:
    if task_name in _HANDLERS and _HANDLERS[task_name] is not handler:
        raise ValueError(f"A handler is already registered for {task_name}.")
    _HANDLERS[task_name] = handler

def get_handler(task_name: str) -> JobHandler | None:
    return _HANDLERS.get(task_name)

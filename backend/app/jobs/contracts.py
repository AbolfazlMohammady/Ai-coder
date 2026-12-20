"""Stable JSON-only background job submission contract."""
import hashlib
import json
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field, field_validator
ALLOWED_TASKS = frozenset({"knowledge.ingest"})
MAX_PAYLOAD_BYTES = 16 * 1024
DEFAULT_MAX_ATTEMPTS = 4
DEFAULT_DEADLINE_SECONDS = 900
class JobSubmission(BaseModel):
    model_config = ConfigDict(extra="forbid")
    task_name: str = Field(min_length=1, max_length=120)
    payload: dict[str, Any]
    idempotency_key: str = Field(min_length=8, max_length=128)
    @field_validator("task_name")
    @classmethod
    def validate_task_name(cls, value: str) -> str:
        if value not in ALLOWED_TASKS: raise ValueError("Unsupported background task.")
        return value
    @field_validator("payload")
    @classmethod
    def validate_payload(cls, value: dict[str, Any]) -> dict[str, Any]:
        try: encoded = json.dumps(value, separators=(",", ":"), ensure_ascii=False, allow_nan=False)
        except (TypeError, ValueError) as exc: raise ValueError("Task payload must be finite JSON data.") from exc
        if len(encoded.encode("utf-8")) > MAX_PAYLOAD_BYTES: raise ValueError("Task payload exceeds the 16 KiB limit.")
        return value
class JobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    task_name: str
    status: str
    attempts: int
    max_attempts: int
    available_at: datetime
    deadline_at: datetime | None
    started_at: datetime | None
    completed_at: datetime | None
    result: dict[str, Any] | None
    error_code: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime
def payload_digest(task_name: str, payload: dict[str, Any]) -> str:
    canonical = json.dumps({"task_name": task_name, "payload": payload}, sort_keys=True,
        separators=(",", ":"), ensure_ascii=False, allow_nan=False)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()
def default_deadline() -> datetime:
    return datetime.now(UTC) + timedelta(seconds=DEFAULT_DEADLINE_SECONDS)

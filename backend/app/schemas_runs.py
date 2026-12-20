"""Public API schemas for the first durable-run vertical slice."""
from datetime import datetime
from typing import Any, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RunCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    goal: str = Field(min_length=1, max_length=4000)
    tool_name: Literal["math.add"] = "math.add"
    tool_input: dict[str, Any]


class RunOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    status: str
    goal: str
    tool_name: str
    result: dict[str, Any] | None
    final_answer: str | None
    error_code: str | None
    error_message: str | None
    status_version: int
    created_at: datetime
    started_at: datetime | None
    completed_at: datetime | None


class RunEventOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    run_id: UUID
    sequence: int
    event_type: str
    payload: dict[str, Any]
    created_at: datetime

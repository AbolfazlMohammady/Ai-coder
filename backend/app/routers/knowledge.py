"""Local-development Knowledge ingestion endpoint.

This endpoint accepts extracted text, not arbitrary file paths or binary uploads.
It is intentionally local-only until authentication and scope authorization exist.
"""
from __future__ import annotations

import re
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.knowledge.jobs import enqueue_text_ingestion
from app.knowledge.service import MAX_SOURCE_BYTES, MAX_SOURCE_CHARS
from app.knowledge.types import MemoryScope, ScopeRef

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


class KnowledgeIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope_type: MemoryScope
    scope_id: str = Field(min_length=1, max_length=200)
    owner_user_id: str | None = Field(default=None, max_length=200)
    filename: str = Field(min_length=1, max_length=512)
    media_type: str = Field(min_length=1, max_length=150)
    text: str = Field(max_length=MAX_SOURCE_CHARS)
    sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    size_bytes: int = Field(ge=0, le=MAX_SOURCE_BYTES)
    metadata: dict = Field(default_factory=dict)

    @field_validator("scope_id", "filename", "media_type")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field must not be blank.")
        return value


class KnowledgeIngestResponse(BaseModel):
    source_id: UUID
    job_id: UUID | None
    parser_status: str
    job_status: str


@router.post("/sources", response_model=KnowledgeIngestResponse, status_code=202)
async def submit_knowledge_source(
    request: KnowledgeIngestRequest,
    session: AsyncSession = Depends(get_session),
):
    scope = ScopeRef(request.scope_type, request.scope_id, request.owner_user_id)
    try:
        async with session.begin():
            source, job = await enqueue_text_ingestion(
                session,
                scope=scope,
                filename=request.filename,
                media_type=request.media_type,
                text=request.text,
                sha256=request.sha256,
                size_bytes=request.size_bytes,
                metadata=request.metadata,
            )
        return KnowledgeIngestResponse(
            source_id=source.id,
            job_id=job.id if job is not None else None,
            parser_status=source.parser_status,
            job_status=job.status if job is not None else "already_processed",
        )
    except ValueError as exc:
        await session.rollback()
        raise HTTPException(status_code=422, detail=str(exc)) from exc

"""Local-development Knowledge ingestion endpoint.

Accepts extracted text or a base64-encoded file. Scope fields are not authenticated;
do not expose this route outside a trusted local development environment.
"""
from __future__ import annotations

import base64
import binascii
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import get_session
from app.knowledge.jobs import enqueue_file_ingestion, enqueue_text_ingestion
from app.knowledge.service import MAX_SOURCE_BYTES, MAX_SOURCE_CHARS
from app.knowledge.types import MemoryScope, ScopeRef

MAX_BASE64_BYTES = 4 * ((MAX_SOURCE_BYTES + 2) // 3)

router = APIRouter(prefix="/api/v1/knowledge", tags=["knowledge"])


class KnowledgeIngestRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    scope_type: MemoryScope
    scope_id: str = Field(min_length=1, max_length=200)
    owner_user_id: str | None = Field(default=None, min_length=1, max_length=200)
    filename: str = Field(min_length=1, max_length=512)
    media_type: str = Field(min_length=1, max_length=150)
    text: str | None = Field(default=None, max_length=MAX_SOURCE_CHARS)
    content_base64: str | None = Field(default=None, max_length=MAX_BASE64_BYTES)
    sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    size_bytes: int = Field(ge=0, le=MAX_SOURCE_BYTES)
    metadata: dict = Field(default_factory=dict)

    @field_validator("scope_id", "filename", "media_type")
    @classmethod
    def reject_blank(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Field must not be blank.")
        return value

    @model_validator(mode="after")
    def require_one_content_form(self):
        if (self.text is None) == (self.content_base64 is None):
            raise ValueError("Provide exactly one of text or content_base64.")
        return self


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
            if request.text is not None:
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
            else:
                try:
                    content = base64.b64decode(request.content_base64 or "", validate=True)
                except (binascii.Error, ValueError) as exc:
                    raise ValueError("content_base64 must be valid base64") from exc
                source, job = await enqueue_file_ingestion(
                    session,
                    scope=scope,
                    filename=request.filename,
                    media_type=request.media_type,
                    content=content,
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

import json
from collections.abc import AsyncIterator
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal, get_session
from app.models import Conversation, Message
from app.providers.openai_compatible import OpenAICompatibleProvider
from app.schemas import ConversationCreate, ConversationOut, MessageCreate, MessageOut

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


@router.get("", response_model=list[ConversationOut])
async def list_conversations(session: AsyncSession = Depends(get_session)):
    result = await session.scalars(select(Conversation).order_by(Conversation.updated_at.desc()))
    return result.all()


@router.post("", response_model=ConversationOut, status_code=201)
async def create_conversation(payload: ConversationCreate, session: AsyncSession = Depends(get_session)):
    conversation = Conversation(title=payload.title)
    session.add(conversation)
    await session.commit()
    await session.refresh(conversation)
    return conversation


@router.get("/{conversation_id}/messages", response_model=list[MessageOut])
async def list_messages(conversation_id: UUID, session: AsyncSession = Depends(get_session)):
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(404, "Conversation not found")
    result = await session.scalars(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at)
    )
    return result.all()


@router.post("/{conversation_id}/chat")
async def chat(
    conversation_id: UUID,
    payload: MessageCreate,
    session: AsyncSession = Depends(get_session),
):
    conversation = await session.get(Conversation, conversation_id)
    if conversation is None:
        raise HTTPException(404, "Conversation not found")

    session.add(Message(conversation_id=conversation_id, role="user", content=payload.content))
    await session.commit()

    result = await session.scalars(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at)
    )
    history = [{"role": message.role, "content": message.content} for message in result.all()]
    provider = OpenAICompatibleProvider()

    async def event_stream() -> AsyncIterator[str]:
        answer: list[str] = []
        try:
            async for token in provider.stream(history):
                answer.append(token)
                event = {"type": "delta", "content": token}
                yield f"data: {json.dumps(event, ensure_ascii=False)}\\n\\n"

            async with SessionLocal() as write_session:
                write_session.add(
                    Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        content="".join(answer),
                    )
                )
                await write_session.commit()
            yield 'data: {"type":"done"}\\n\\n'
        except Exception as exc:
            detail = str(exc) if isinstance(exc, RuntimeError) else "The model provider request failed."
            event = {"type": "error", "message": detail}
            yield f"data: {json.dumps(event, ensure_ascii=False)}\\n\\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

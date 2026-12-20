import json
from collections.abc import AsyncIterator
from contextlib import aclosing
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db import SessionLocal, get_session
from app.models import Conversation, Message
from app.providers.openai_compatible import ProviderError
from app.providers.registry import get_chat_provider
from app.schemas import ConversationCreate, ConversationOut, MessageCreate, MessageOut

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


# Public error messages are deliberately independent of upstream exception text.
# This keeps credentials, internal URLs and transport diagnostics out of SSE.
_PROVIDER_ERROR_RESPONSES: dict[str, tuple[str, str]] = {
    "inference_unavailable": (
        "inference_unavailable",
        "The configured local model runtime is unavailable. " 
        "Start the selected local inference service and check its health.",
    ),
    "inference_timeout": (
        "inference_timeout",
        "The local model request timed out. Check model load and runtime capacity, then retry.",
    ),
    "inference_protocol_error": (
        "inference_protocol_error",
        "The local model runtime returned an invalid or incomplete response. " 
        "Check runtime compatibility and logs.",
    ),
    "configured_model_not_loaded": (
        "model_not_loaded",
        "The inference service is reachable, but the configured model is not loaded. " 
        "Load the configured model before retrying.",
    ),
    "model_not_loaded": (
        "model_not_loaded",
        "The configured local model is not loaded. Load the model before retrying.",
    ),
    "model_missing": (
        "model_missing",
        "The configured model artifact is missing. Supply a valid local model artifact " 
        "and restart the selected runtime.",
    ),
    "inference_rate_limited": (
        "inference_overloaded",
        "The local model runtime is busy. Wait briefly and retry.",
    ),
    "inference_overloaded": (
        "inference_overloaded",
        "The local model runtime is busy. Wait briefly and retry.",
    ),
    "inference_auth_failed": (
        "inference_configuration_error",
        "The local inference runtime rejected its configured local credentials. " 
        "Check the local runtime configuration.",
    ),
    "inference_endpoint_not_found": (
        "inference_configuration_error",
        "The selected local inference runtime does not expose the required API endpoint. " 
        "Check the backend/runtime configuration.",
    ),
    "inference_upstream_error": (
        "inference_unavailable",
        "The local model runtime reported an internal error. " 
        "Check its local logs and retry when healthy.",
    ),
    "inference_endpoint_rejected": (
        "inference_configuration_error",
        "The local inference runtime rejected the request. Check model and runtime compatibility.",
    ),
}


def _sse_event(payload: dict[str, str]) -> str:
    return f"data: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _provider_error_event(error: ProviderError) -> str:
    code, message = _PROVIDER_ERROR_RESPONSES.get(
        error.code,
        (
            "inference_error",
            "The local model request failed. Check the selected runtime configuration and retry.",
        ),
    )
    return _sse_event({"type": "error", "code": code, "message": message})


def _unexpected_error_event() -> str:
    return _sse_event(
        {
            "type": "error",
            "code": "inference_error",
            "message": (
                "The local model request failed unexpectedly. "
                "Check the API and local runtime logs."
            ),
        }
    )


def _persistence_error_event() -> str:
    return _sse_event(
        {
            "type": "error",
            "code": "conversation_persistence_error",
            "message": (
                "The response was generated but could not be saved to conversation history. "
                "Check database readiness before retrying."
            ),
        }
    )


def _empty_response_error_event() -> str:
    return _sse_event(
        {
            "type": "error",
            "code": "inference_empty_response",
            "message": (
                "The local model returned no user-visible text. "
                "Tool-call execution is not enabled; "
                "check the model/runtime response configuration."
            ),
        }
    )


@router.get("", response_model=list[ConversationOut])
async def list_conversations(session: AsyncSession = Depends(get_session)):
    result = await session.scalars(select(Conversation).order_by(Conversation.updated_at.desc()))
    return result.all()


@router.post("", response_model=ConversationOut, status_code=201)
async def create_conversation(
    payload: ConversationCreate,
    session: AsyncSession = Depends(get_session),
):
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
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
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

    # The user turn is durable even if generation later fails or is interrupted.
    session.add(Message(conversation_id=conversation_id, role="user", content=payload.content))
    await session.commit()
    result = await session.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.created_at)
    )
    history = [{"role": message.role, "content": message.content} for message in result.all()]
    provider = get_chat_provider()

    async def event_stream() -> AsyncIterator[str]:
        answer: list[str] = []
        try:
            provider_stream = provider.stream(history)
            # Explicitly close the provider iterator on normal completion, upstream
            # failure or StreamingResponse cancellation after a client disconnect.
            async with aclosing(provider_stream) as stream:
                async for token in stream:
                    answer.append(token)
                    yield _sse_event({"type": "delta", "content": token})
        except ProviderError as exc:
            yield _provider_error_event(exc)
            return
        except Exception:
            # Never serialize arbitrary exception text into a client-visible event.
            yield _unexpected_error_event()
            return

        # An empty stream is not a successful assistant turn (and may indicate
        # an unsupported tool-call-only response).
        if not answer:
            yield _empty_response_error_event()
            return

        try:
            async with SessionLocal() as write_session:
                write_session.add(
                    Message(
                        conversation_id=conversation_id,
                        role="assistant",
                        content="".join(answer),
                    )
                )
                await write_session.commit()
        except Exception:
            yield _persistence_error_event()
            return

        yield _sse_event({"type": "done"})
        # asyncio.CancelledError is intentionally not caught: ASGI cancellation
        # propagates to the provider and aclosing releases its HTTP/SSE resources.

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )

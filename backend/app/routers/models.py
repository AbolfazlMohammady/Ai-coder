from fastapi import APIRouter

from app.config import settings
from app.providers.registry import get_chat_provider

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("/active")
async def active_model():
    provider = get_chat_provider()
    healthy = await provider.health()
    return {
        "backend": settings.inference_backend,
        "model": settings.llm_model,
        "base_url": settings.llm_base_url,
        "healthy": healthy,
        "deployment": "self-hosted",
    }

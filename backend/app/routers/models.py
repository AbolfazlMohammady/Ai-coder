from fastapi import APIRouter

from app.config import settings
from app.providers.registry import get_chat_provider

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("/active")
async def active_model():
    mode = settings.inference_mode
    healthy = await get_chat_provider().health()
    return {
        "mode": mode,
        "backend": settings.inference_backend,
        "model": settings.llm_model if mode == "local" else None,
        "base_url": settings.llm_base_url if mode == "local" else None,
        "healthy": healthy,
        "ready": healthy,
        "deployment": "self-hosted" if mode == "local" else "demo",
        "label": "DEMO MOCK — NOT AN AI MODEL" if mode == "mock" else "LOCAL MODEL",
    }


@router.get("/ready")
async def model_readiness():
    provider = get_chat_provider()
    ready = await provider.health()
    return {
        "ready": ready,
        "mode": settings.inference_mode,
        "label": "DEMO MOCK — NOT AN AI MODEL" if settings.inference_mode == "mock" else "LOCAL MODEL",
    }

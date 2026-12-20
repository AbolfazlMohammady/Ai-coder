from fastapi import APIRouter

from app.providers.registry import get_chat_provider

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("/active")
async def active_model():
    status = await get_chat_provider().health_status()
    return {
        **status.model_dump(),
        "ready": status.ready,
        "healthy": status.provider_available,
        "deployment": "demo" if status.demo else "self-hosted",
        "label": "DEMO MOCK — NOT AN AI MODEL" if status.demo else "LOCAL MODEL",
    }


@router.get("/ready")
async def model_readiness():
    status = await get_chat_provider().health_status()
    return {
        "ready": status.ready,
        "mode": status.mode,
        "backend": status.backend,
        "provider_available": status.provider_available,
        "inference_service_available": status.inference_service_available,
        "model_loaded": status.model_loaded,
        "configured_model": status.configured_model,
        "actual_model": status.actual_model,
        "demo": status.demo,
        "error_code": status.error_code,
        "message": status.message,
        "label": "DEMO MOCK — NOT AN AI MODEL" if status.demo else "LOCAL MODEL",
    }

from fastapi import APIRouter, HTTPException

from app.config import settings
from app.providers.registry import get_chat_provider

router = APIRouter(prefix="/api/models", tags=["models"])


@router.get("/active")
async def active_model():
    status = await get_chat_provider().health_status()
    return {
        **status.model_dump(exclude={"available_models"}),
        "ready": status.ready,
        "healthy": status.inference_service_healthy,
        "deployment": "demo" if status.demo else "self-hosted",
        "label": (
            "DEMO MOCK — NOT AN AI MODEL"
            if status.demo
            else "LOCAL MODEL READY"
            if status.ready
            else "LOCAL INFERENCE — NOT READY"
        ),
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
        "inference_service_healthy": status.inference_service_healthy,
        "model_catalog_match": status.model_catalog_match,
        "model_load_state": status.model_load_state,
        "model_loaded": status.model_loaded,
        "configured_model": status.configured_model,
        "actual_model": status.actual_model,
        "capabilities": status.capabilities.model_dump(),
        "demo": status.demo,
        "error_code": status.error_code,
        "message": status.message,
        "label": (
            "DEMO MOCK — NOT AN AI MODEL"
            if status.demo
            else "LOCAL MODEL READY"
            if status.ready
            else "LOCAL INFERENCE — NOT READY"
        ),
    }


@router.post("/generation-check")
async def generation_check():
    """Run an explicit bounded local generation probe in trusted local environments."""
    if settings.environment.strip().lower() not in {"development", "local", "test"}:
        raise HTTPException(status_code=404, detail="Not found")
    return await get_chat_provider().generation_smoke_test()

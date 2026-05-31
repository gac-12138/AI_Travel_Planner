from __future__ import annotations

from fastapi import APIRouter

from backend.core.config import get_settings


router = APIRouter(tags=["health"])


@router.get("/health")
def health_check() -> dict:
    settings = get_settings()
    return {
        "status": "ok",
        "app": settings.app_name,
        "version": settings.app_version,
        "environment": settings.environment,
        "rag_data_path": str(settings.rag_data_path),
        "rag_data_exists": settings.rag_data_path.exists(),
        "minimax_configured": bool(settings.minimax_api_key),
        "minimax_model": settings.minimax_model,
        "minimax_image_configured": bool(settings.minimax_api_key),
        "minimax_image_model": settings.minimax_image_model,
        "weather_configured": bool(settings.weather_api_key),
        "weather_api_base": settings.weather_api_base,
    }

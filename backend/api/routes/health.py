"""Health check endpoints."""

from fastapi import APIRouter, Depends

from backend.api.schemas.common import HealthResponse
from backend.config.settings import Settings, get_settings

router = APIRouter(tags=["Health"])


@router.get("/health", response_model=HealthResponse)
def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    return HealthResponse(
        status="healthy",
        app_name=settings.app_name,
        environment=settings.app_env,
    )

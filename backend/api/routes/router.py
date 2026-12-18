"""Aggregate v1 API router."""

from fastapi import APIRouter, Depends

from backend.api.middleware.auth import require_auth_if_enabled
from backend.api.routes import (
    ai_modules,
    analysis,
    auth,
    datasets,
    decision_support,
    health,
    ml,
    multimodal,
)

api_router = APIRouter(dependencies=[Depends(require_auth_if_enabled)])
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(datasets.router)
api_router.include_router(analysis.router)
api_router.include_router(ml.router)
api_router.include_router(decision_support.router)
api_router.include_router(ai_modules.router)
api_router.include_router(multimodal.router)

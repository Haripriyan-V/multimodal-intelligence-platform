"""Aggregate v1 API router."""

from fastapi import APIRouter

from backend.api.routes import ai_modules, analysis, datasets, decision_support, health, ml

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(datasets.router)
api_router.include_router(analysis.router)
api_router.include_router(ml.router)
api_router.include_router(decision_support.router)
api_router.include_router(ai_modules.router)

"""Data analysis, cleaning, and visualization API routes."""

from fastapi import APIRouter, Depends

from backend.api.controllers.analysis_controller import (
    clean_dataset_controller,
    eda_controller,
    engineer_features_controller,
    render_chart_controller,
)
from backend.api.schemas.analysis import (
    CleanDatasetRequest,
    CleanDatasetResponse,
    EDARequest,
    EDAResponse,
    FeatureEngineeringRequest,
    RenderChartRequest,
    RenderChartResponse,
)
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/analysis", tags=["Data Science & Analysis"])


@router.post("/eda", response_model=EDAResponse)
def run_eda_endpoint(
    payload: EDARequest,
    settings: Settings = Depends(get_settings),
):
    return eda_controller(payload=payload, settings=settings)


@router.post("/clean", response_model=CleanDatasetResponse)
def clean_dataset_endpoint(
    payload: CleanDatasetRequest,
    settings: Settings = Depends(get_settings),
):
    return clean_dataset_controller(payload=payload, settings=settings)


@router.post("/engineer")
def engineer_features_endpoint(
    payload: FeatureEngineeringRequest,
    settings: Settings = Depends(get_settings),
):
    return engineer_features_controller(payload=payload, settings=settings)


@router.post("/chart", response_model=RenderChartResponse)
def render_chart_endpoint(
    payload: RenderChartRequest,
    settings: Settings = Depends(get_settings),
):
    return render_chart_controller(payload=payload, settings=settings)

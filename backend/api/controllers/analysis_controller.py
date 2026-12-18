"""Data analysis and cleaning controller."""

from __future__ import annotations

from typing import Any, Dict

from backend.api.schemas.analysis import (
    CleanDatasetRequest,
    EDARequest,
    FeatureEngineeringRequest,
    RenderChartRequest,
)
from backend.config.settings import Settings
from backend.services.analysis_service import AnalysisService


def eda_controller(payload: EDARequest, settings: Settings) -> Dict[str, Any]:
    service = AnalysisService(settings)
    return service.run_exploratory_analysis(
        dataset_id=payload.dataset_id,
        correlation_method=payload.correlation_method,
        include_charts=payload.include_charts,
    )


def clean_dataset_controller(payload: CleanDatasetRequest, settings: Settings) -> Dict[str, Any]:
    service = AnalysisService(settings)
    return service.clean_and_save_dataset(
        dataset_id=payload.dataset_id,
        drop_duplicates=payload.drop_duplicates,
        missing_strategy=payload.missing_strategy,
        type_map=payload.type_map,
        outlier_strategy=payload.outlier_strategy,
        fill_value=payload.fill_value,
    )


def engineer_features_controller(
    payload: FeatureEngineeringRequest, settings: Settings
) -> Dict[str, Any]:
    service = AnalysisService(settings)
    return service.engineer_dataset_features(
        dataset_id=payload.dataset_id,
        target_column=payload.target_column,
        scaling=payload.scaling,
        encoding=payload.encoding,
        extract_dates=payload.extract_dates,
        numeric_transform_columns=payload.numeric_transform_columns,
        numeric_transform_method=payload.numeric_transform_method,
    )


def render_chart_controller(payload: RenderChartRequest, settings: Settings) -> Dict[str, Any]:
    service = AnalysisService(settings)
    return service.render_chart(
        dataset_id=payload.dataset_id,
        chart_type=payload.chart_type,
        column=payload.column,
        y_column=payload.y_column,
    )

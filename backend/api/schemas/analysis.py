"""Data cleaning, EDA, and visualization Pydantic schemas."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class EDARequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    correlation_method: Literal["pearson", "spearman", "kendall"] = "pearson"
    include_charts: bool = True


class EDAResponse(BaseModel):
    dataset_id: str
    overview: Dict[str, Any]
    missing_values: Dict[str, Any]
    statistical_summary: Dict[str, Any]
    correlations: Dict[str, Any]
    outliers: Dict[str, Any]
    preview: List[Dict[str, Any]]
    analytical_summary: Optional[Dict[str, Any]] = None
    charts: Optional[Dict[str, Any]] = None


class CleanDatasetRequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    drop_duplicates: bool = True
    missing_strategy: Literal[
        "auto", "drop_rows", "drop_columns", "mean", "median", "mode", "constant"
    ] = "auto"
    outlier_strategy: Optional[Literal["cap", "remove"]] = None
    type_map: Optional[Dict[str, str]] = None
    fill_value: Optional[Any] = None


class CleanDatasetResponse(BaseModel):
    source_dataset_id: str
    cleaned_dataset_id: str
    report: Dict[str, Any]
    preview: List[Dict[str, Any]]


class FeatureEngineeringRequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    target_column: Optional[str] = None
    scaling: Literal["standard", "minmax", "none"] = "standard"
    encoding: Literal["onehot", "ordinal"] = "onehot"
    extract_dates: bool = True
    numeric_transform_columns: Optional[List[str]] = None
    numeric_transform_method: Literal["log1p", "sqrt", "square", "bin_quantile"] = "log1p"


class RenderChartRequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    chart_type: Literal["histogram", "bar", "scatter", "correlation_heatmap"]
    column: Optional[str] = None
    y_column: Optional[str] = None


class RenderChartResponse(BaseModel):
    dataset_id: str
    chart_type: str
    image_base64_png: str

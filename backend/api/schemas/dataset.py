"""Dataset upload and preview Pydantic schemas."""

from typing import Any, Dict, List
from pydantic import BaseModel, Field


class DatasetItem(BaseModel):
    dataset_id: str
    filename: str
    category: str
    size_bytes: int
    extension: str


class DatasetListResponse(BaseModel):
    count: int
    datasets: List[DatasetItem]


class DatasetUploadResponse(BaseModel):
    dataset_id: str
    filename: str
    category: str
    rows: int
    columns: int
    column_names: List[str]
    dtypes: Dict[str, str]
    missing_counts: Dict[str, int]
    duplicate_rows: int
    preview: List[Dict[str, Any]]


class DatasetPreviewResponse(BaseModel):
    dataset_id: str
    source_name: str
    rows: int
    columns: int
    column_names: List[str]
    dtypes: Dict[str, str]
    missing_counts: Dict[str, int]
    duplicate_rows: int
    preview: List[Dict[str, Any]] = Field(default_factory=list)

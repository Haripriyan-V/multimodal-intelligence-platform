"""Machine Learning training and inference Pydantic schemas."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class TrainModelRequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    task_type: Literal["classification", "regression", "clustering"]
    algorithm: Optional[str] = None
    target_column: Optional[str] = None
    feature_columns: Optional[List[str]] = None
    test_size: float = Field(default=0.2, ge=0.05, le=0.5)
    random_state: int = 42
    n_clusters: int = Field(default=3, ge=2, le=20)
    scaling: Literal["standard", "minmax", "none"] = "standard"
    encoding: Literal["onehot", "ordinal"] = "onehot"
    model_name: Optional[str] = None
    hyperparams: Optional[Dict[str, Any]] = None
    tune_hyperparameters: bool = False


class TrainModelResponse(BaseModel):
    model_id: str
    created_at: str
    task_type: str
    algorithm: str
    target_column: Optional[str] = None
    feature_columns: List[str]
    feature_types: Dict[str, List[str]]
    ignored_high_cardinality: List[str] = Field(default_factory=list)
    class_labels: Optional[List[str]] = None
    train_samples: int
    test_samples: int
    test_size: float
    supports_out_of_sample_prediction: bool
    tuned: bool = False
    best_params: Optional[Dict[str, Any]] = None
    best_cv_score: Optional[float] = None
    metrics: Dict[str, Any]
    feature_importances: List[Dict[str, Any]]
    performance_chart_base64: Optional[str] = None


class CompareModelsRequest(BaseModel):
    dataset_id: str = Field(..., min_length=1)
    task_type: Literal["classification", "regression", "clustering"]
    target_column: Optional[str] = None
    algorithms: Optional[List[str]] = None
    test_size: float = Field(default=0.2, ge=0.05, le=0.5)
    n_clusters: int = Field(default=3, ge=2, le=20)
    tune_hyperparameters: bool = False


class CompareModelsResponse(BaseModel):
    task_type: str
    target_column: Optional[str] = None
    best_model_id: str
    best_algorithm: str
    best_model: TrainModelResponse
    comparison: List[Dict[str, Any]]
    errors: List[Dict[str, str]] = Field(default_factory=list)


class SuggestTaskResponse(BaseModel):
    target_column: str
    recommended_task: str
    nunique: int
    reason: str


class ModelListResponse(BaseModel):
    count: int
    models: List[Dict[str, Any]]


class PredictRequest(BaseModel):
    model_id: str = Field(..., min_length=1)
    records: List[Dict[str, Any]] = Field(..., min_length=1)


class PredictResponse(BaseModel):
    model_id: str
    task_type: str
    algorithm: str
    target_column: Optional[str] = None
    feature_columns: List[str]
    count: int
    predictions: List[Dict[str, Any]]

"""Machine Learning training and prediction API routes."""

from typing import Dict, List
from fastapi import APIRouter, Depends, Query

from backend.api.controllers.ml_controller import (
    compare_models_controller,
    get_algorithms_controller,
    get_model_controller,
    list_models_controller,
    predict_controller,
    suggest_task_controller,
    train_model_controller,
)
from backend.api.schemas.ml import (
    CompareModelsRequest,
    CompareModelsResponse,
    ModelListResponse,
    PredictRequest,
    PredictResponse,
    SuggestTaskResponse,
    TrainModelRequest,
    TrainModelResponse,
)
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/ml", tags=["Machine Learning"])


@router.get("/algorithms", response_model=Dict[str, List[str]])
def get_supported_algorithms():
    return get_algorithms_controller()


@router.get("/suggest-task", response_model=SuggestTaskResponse)
def suggest_task_endpoint(
    dataset_id: str = Query(..., min_length=1),
    target_column: str = Query(..., min_length=1),
    settings: Settings = Depends(get_settings),
):
    return suggest_task_controller(
        dataset_id=dataset_id, target_column=target_column, settings=settings
    )


@router.post("/train", response_model=TrainModelResponse)
def train_model_endpoint(
    payload: TrainModelRequest,
    settings: Settings = Depends(get_settings),
):
    return train_model_controller(payload=payload, settings=settings)


@router.post("/compare", response_model=CompareModelsResponse)
def compare_models_endpoint(
    payload: CompareModelsRequest,
    settings: Settings = Depends(get_settings),
):
    return compare_models_controller(payload=payload, settings=settings)


@router.get("/models", response_model=ModelListResponse)
def list_models_endpoint(settings: Settings = Depends(get_settings)):
    return list_models_controller(settings=settings)


@router.get("/models/{model_id}")
def get_model_endpoint(model_id: str, settings: Settings = Depends(get_settings)):
    return get_model_controller(model_id=model_id, settings=settings)


@router.post("/predict", response_model=PredictResponse)
def predict_endpoint(
    payload: PredictRequest,
    settings: Settings = Depends(get_settings),
):
    return predict_controller(payload=payload, settings=settings)

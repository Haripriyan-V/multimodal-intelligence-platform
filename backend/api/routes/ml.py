"""Machine Learning training and prediction API routes."""

from typing import Dict, List
from fastapi import APIRouter, Depends

from backend.api.controllers.ml_controller import (
    get_algorithms_controller,
    get_model_controller,
    list_models_controller,
    predict_controller,
    train_model_controller,
)
from backend.api.schemas.ml import (
    ModelListResponse,
    PredictRequest,
    PredictResponse,
    TrainModelRequest,
    TrainModelResponse,
)
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/ml", tags=["Machine Learning"])


@router.get("/algorithms", response_model=Dict[str, List[str]])
def get_supported_algorithms():
    return get_algorithms_controller()


@router.post("/train", response_model=TrainModelResponse)
def train_model_endpoint(
    payload: TrainModelRequest,
    settings: Settings = Depends(get_settings),
):
    return train_model_controller(payload=payload, settings=settings)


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

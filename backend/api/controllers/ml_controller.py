"""Machine Learning controller."""

from __future__ import annotations

from typing import Any, Dict

from backend.api.schemas.ml import CompareModelsRequest, PredictRequest, TrainModelRequest
from backend.config.settings import Settings
from backend.services.ml_service import MLService


def get_algorithms_controller() -> Dict[str, Any]:
    return MLService.get_supported_algorithms()


def suggest_task_controller(
    dataset_id: str, target_column: str, settings: Settings
) -> Dict[str, Any]:
    return MLService(settings).suggest_task(dataset_id=dataset_id, target_column=target_column)


def train_model_controller(payload: TrainModelRequest, settings: Settings) -> Dict[str, Any]:
    service = MLService(settings)
    return service.train(
        dataset_id=payload.dataset_id,
        task_type=payload.task_type,
        algorithm=payload.algorithm,
        target_column=payload.target_column,
        feature_columns=payload.feature_columns,
        test_size=payload.test_size,
        random_state=payload.random_state,
        n_clusters=payload.n_clusters,
        scaling=payload.scaling,
        encoding=payload.encoding,
        model_name=payload.model_name,
        hyperparams=payload.hyperparams,
        tune_hyperparameters=payload.tune_hyperparameters,
    )


def compare_models_controller(payload: CompareModelsRequest, settings: Settings) -> Dict[str, Any]:
    return MLService(settings).compare(
        dataset_id=payload.dataset_id,
        task_type=payload.task_type,
        target_column=payload.target_column,
        algorithms=payload.algorithms,
        test_size=payload.test_size,
        n_clusters=payload.n_clusters,
        tune_hyperparameters=payload.tune_hyperparameters,
    )


def list_models_controller(settings: Settings) -> Dict[str, Any]:
    service = MLService(settings)
    return service.list_models()


def get_model_controller(model_id: str, settings: Settings) -> Dict[str, Any]:
    service = MLService(settings)
    return service.get_model_info(model_id=model_id)


def predict_controller(payload: PredictRequest, settings: Settings) -> Dict[str, Any]:
    service = MLService(settings)
    return service.predict(model_id=payload.model_id, records=payload.records)

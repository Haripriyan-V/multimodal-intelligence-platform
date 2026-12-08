"""Machine Learning training, model registry, and prediction service."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from ai_modules.data_science.data_collection.loader import load_dataset
from ai_modules.machine_learning import (
    CLASSIFICATION_ALGORITHMS,
    CLUSTERING_ALGORITHMS,
    REGRESSION_ALGORITHMS,
    list_saved_models,
    predict_from_records,
    train_model,
)
from backend.config.settings import Settings
from backend.utils.file_manager import resolve_dataset_path


class MLService:
    """Orchestrate ML model training, listing, inspection, and inference."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()

    @staticmethod
    def get_supported_algorithms() -> Dict[str, List[str]]:
        return {
            "classification": list(CLASSIFICATION_ALGORITHMS),
            "regression": list(REGRESSION_ALGORITHMS),
            "clustering": list(CLUSTERING_ALGORITHMS),
        }

    def train(
        self,
        dataset_id: str,
        task_type: str,
        algorithm: Optional[str] = None,
        target_column: Optional[str] = None,
        feature_columns: Optional[List[str]] = None,
        test_size: float = 0.2,
        random_state: int = 42,
        n_clusters: int = 3,
        scaling: str = "standard",
        encoding: str = "onehot",
        model_name: Optional[str] = None,
        hyperparams: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        path = resolve_dataset_path(self.settings.datasets_dir, dataset_id)
        df = load_dataset(path)
        return train_model(
            df=df,
            task_type=task_type,
            algorithm=algorithm,
            target_column=target_column,
            feature_columns=feature_columns,
            test_size=test_size,
            random_state=random_state,
            n_clusters=n_clusters,
            scaling=scaling,
            encoding=encoding,
            models_dir=self.settings.models_dir,
            model_name=model_name,
            hyperparams=hyperparams,
        )

    def list_models(self) -> Dict[str, Any]:
        models = list_saved_models(models_dir=self.settings.models_dir)
        return {"count": len(models), "models": models}

    def get_model_info(self, model_id: str) -> Dict[str, Any]:
        config_path = self.settings.models_dir / "model_configs" / f"{model_id}.json"
        if not config_path.exists():
            raise FileNotFoundError(f"Model '{model_id}' not found.")
        return json.loads(config_path.read_text(encoding="utf-8"))

    def predict(self, model_id: str, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        return predict_from_records(
            model_id_or_path=model_id,
            records=records,
            models_dir=self.settings.models_dir,
        )

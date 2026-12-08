"""Leakage-free model training, splitting, evaluation, and serialization."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union
import uuid

import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

from ai_modules.data_science.data_collection.loader import validate_dataframe
from ai_modules.data_science.feature_engineering.engineer import (
    build_preprocessing_pipeline,
    infer_feature_types,
)
from ai_modules.machine_learning.classification.classifiers import (
    CLASSIFICATION_ALGORITHMS,
    get_classifier,
)
from ai_modules.machine_learning.clustering.clusterers import (
    CLUSTERING_ALGORITHMS,
    get_clusterer,
)
from ai_modules.machine_learning.model_evaluation.evaluator import (
    evaluate_classification,
    evaluate_clustering,
    evaluate_regression,
    extract_feature_importances,
)
from ai_modules.machine_learning.regression.regressors import (
    REGRESSION_ALGORITHMS,
    get_regressor,
)

SUPPORTED_TASK_TYPES = ("classification", "regression", "clustering")


def _resolve_model_dirs(models_dir: Union[str, Path]) -> tuple[Path, Path]:
    base = Path(models_dir)
    trained_dir = base / "trained"
    configs_dir = base / "model_configs"
    trained_dir.mkdir(parents=True, exist_ok=True)
    configs_dir.mkdir(parents=True, exist_ok=True)
    return trained_dir, configs_dir


def train_model(
    df: pd.DataFrame,
    task_type: str,
    algorithm: Optional[str] = None,
    target_column: Optional[str] = None,
    feature_columns: Optional[Sequence[str]] = None,
    test_size: float = 0.2,
    random_state: int = 42,
    n_clusters: int = 3,
    scaling: str = "standard",
    encoding: str = "onehot",
    models_dir: Union[str, Path] = "models",
    model_name: Optional[str] = None,
    hyperparams: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Train, evaluate, and serialize a leakage-free Scikit-learn pipeline."""
    validate_dataframe(df, min_rows=5)

    task = task_type.strip().lower()
    if task not in SUPPORTED_TASK_TYPES:
        raise ValueError(
            f"Unsupported task_type '{task_type}'. Supported: {list(SUPPORTED_TASK_TYPES)}"
        )

    if not 0.05 <= test_size <= 0.5:
        raise ValueError("test_size must be between 0.05 and 0.5.")

    working = df.copy()

    if task in {"classification", "regression"}:
        if not target_column or target_column not in working.columns:
            raise ValueError(
                f"A valid target_column is required for '{task}'. Got: '{target_column}'."
            )
        working = working.dropna(subset=[target_column]).reset_index(drop=True)
        if len(working) < 5:
            raise ValueError("At least 5 rows with non-null target values are required for training.")

    if feature_columns is not None:
        missing_feats = [c for c in feature_columns if c not in working.columns]
        if missing_feats:
            raise ValueError(f"Requested feature_columns not found: {missing_feats}")
        selected_cols = [c for c in feature_columns if c != target_column]
    else:
        selected_cols = [str(c) for c in working.columns if c != target_column]

    if not selected_cols:
        raise ValueError("No feature columns available for training.")

    inferred = infer_feature_types(working[selected_cols])
    num_cols = inferred["numeric"]
    cat_cols = inferred["categorical"]
    usable_features = num_cols + cat_cols
    if not usable_features:
        raise ValueError(
            "No usable numeric or low-cardinality categorical features remained after filtering."
        )

    X = working[usable_features]
    preprocessor = build_preprocessing_pipeline(
        numeric_features=num_cols,
        categorical_features=cat_cols,
        scaling=scaling,
        encoding=encoding,
    )

    model_id = (
        f"{model_name}_{uuid.uuid4().hex[:8]}"
        if model_name
        else f"{task}_{algorithm or 'default'}_{datetime.now(timezone.utc).strftime('%Y%m%d%H%M%S')}_{uuid.uuid4().hex[:6]}"
    )

    label_encoder: Optional[LabelEncoder] = None
    class_labels: Optional[List[str]] = None
    train_samples = len(X)
    test_samples = 0
    supports_out_of_sample_prediction = True

    if task == "classification":
        algo = (algorithm or "random_forest").strip().lower()
        if algo not in CLASSIFICATION_ALGORITHMS:
            raise ValueError(
                f"Unsupported classification algorithm '{algo}'. Supported: {list(CLASSIFICATION_ALGORITHMS)}"
            )
        y_raw = working[target_column]
        if y_raw.nunique() < 2:
            raise ValueError("Classification target column must have at least 2 distinct classes.")

        label_encoder = LabelEncoder()
        y_encoded = label_encoder.fit_transform(y_raw.astype(str))
        class_labels = [str(c) for c in label_encoder.classes_]

        class_counts = np.bincount(y_encoded)
        n_classes = len(class_counts)
        min_count = int(class_counts.min())
        expected_test_count = max(1, int(round(len(X) * test_size)))
        stratify = y_encoded if (min_count >= 2 and expected_test_count >= n_classes) else None

        X_train, X_test, y_train, y_test = train_test_split(
            X,
            y_encoded,
            test_size=test_size,
            random_state=random_state,
            stratify=stratify,
        )
        estimator = get_classifier(algo, random_state=random_state, hyperparams=hyperparams)
        pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("model", estimator)])
        pipeline.fit(X_train, y_train)

        y_pred = pipeline.predict(X_test)
        y_proba = pipeline.predict_proba(X_test) if hasattr(pipeline, "predict_proba") else None
        metrics = evaluate_classification(
            y_true=y_test,
            y_pred=y_pred,
            y_proba=y_proba,
            labels=list(range(len(class_labels))),
        )
        metrics["class_labels"] = class_labels
        train_samples = len(X_train)
        test_samples = len(X_test)

    elif task == "regression":
        algo = (algorithm or "random_forest").strip().lower()
        if algo not in REGRESSION_ALGORITHMS:
            raise ValueError(
                f"Unsupported regression algorithm '{algo}'. Supported: {list(REGRESSION_ALGORITHMS)}"
            )
        try:
            y = pd.to_numeric(working[target_column], errors="raise").to_numpy(dtype=float)
        except Exception as exc:
            raise ValueError(
                f"Regression target column '{target_column}' must be numeric: {exc}"
            ) from exc

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )
        estimator = get_regressor(algo, random_state=random_state, hyperparams=hyperparams)
        pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("model", estimator)])
        pipeline.fit(X_train, y_train)

        y_pred = pipeline.predict(X_test)
        metrics = evaluate_regression(y_true=y_test, y_pred=y_pred)
        train_samples = len(X_train)
        test_samples = len(X_test)

    else:  # clustering
        algo = (algorithm or "kmeans").strip().lower()
        if algo not in CLUSTERING_ALGORITHMS:
            raise ValueError(
                f"Unsupported clustering algorithm '{algo}'. Supported: {list(CLUSTERING_ALGORITHMS)}"
            )
        estimator = get_clusterer(
            algo,
            n_clusters=n_clusters,
            random_state=random_state,
            hyperparams=hyperparams,
        )
        pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("model", estimator)])
        labels = pipeline.fit_predict(X)
        X_transformed = pipeline.named_steps["preprocessor"].transform(X)
        metrics = evaluate_clustering(
            X_transformed=X_transformed,
            labels=labels,
            estimator=pipeline.named_steps["model"],
        )
        supports_out_of_sample_prediction = hasattr(pipeline.named_steps["model"], "predict")

    feature_importances = extract_feature_importances(pipeline)
    trained_dir, configs_dir = _resolve_model_dirs(models_dir)
    artifact_path = trained_dir / f"{model_id}.joblib"
    config_path = configs_dir / f"{model_id}.json"

    bundle = {
        "model_id": model_id,
        "pipeline": pipeline,
        "task_type": task,
        "algorithm": algo,
        "target_column": target_column,
        "feature_columns": usable_features,
        "feature_types": {"numeric": num_cols, "categorical": cat_cols},
        "class_labels": class_labels,
        "supports_out_of_sample_prediction": supports_out_of_sample_prediction,
    }
    joblib.dump(bundle, artifact_path)

    config_payload: Dict[str, Any] = {
        "model_id": model_id,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "task_type": task,
        "algorithm": algo,
        "target_column": target_column,
        "feature_columns": usable_features,
        "feature_types": {"numeric": num_cols, "categorical": cat_cols},
        "ignored_high_cardinality": inferred["high_cardinality"],
        "class_labels": class_labels,
        "train_samples": int(train_samples),
        "test_samples": int(test_samples),
        "test_size": test_size if task != "clustering" else 0.0,
        "supports_out_of_sample_prediction": supports_out_of_sample_prediction,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "artifact_path": str(artifact_path),
    }
    config_path.write_text(json.dumps(config_payload, indent=2), encoding="utf-8")
    config_payload["config_path"] = str(config_path)
    return config_payload


def list_saved_models(models_dir: Union[str, Path] = "models") -> List[Dict[str, Any]]:
    """Return metadata records for all serialized models in models/model_configs/."""
    configs_dir = Path(models_dir) / "model_configs"
    if not configs_dir.exists():
        return []

    records: List[Dict[str, Any]] = []
    for path in sorted(configs_dir.glob("*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
        try:
            records.append(json.loads(path.read_text(encoding="utf-8")))
        except Exception:
            continue
    return records

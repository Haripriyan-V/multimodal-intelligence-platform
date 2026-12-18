"""Leakage-free model training, target validation, tuning, comparison, and serialization."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Sequence, Union
import uuid

import joblib
import numpy as np
import pandas as pd
from pandas.api.types import is_bool_dtype, is_numeric_dtype
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder

from ai_modules.data_science.data_collection.loader import validate_dataframe
from ai_modules.data_science.feature_engineering.engineer import (
    build_preprocessing_pipeline,
    extract_datetime_features,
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
    render_ml_performance_chart,
)
from ai_modules.machine_learning.regression.regressors import (
    REGRESSION_ALGORITHMS,
    get_regressor,
)

SUPPORTED_TASK_TYPES = ("classification", "regression", "clustering")

TUNING_PARAM_GRIDS: Dict[str, Dict[str, Dict[str, List[Any]]]] = {
    "classification": {
        "logistic_regression": {"model__C": [0.1, 1.0, 10.0]},
        "random_forest": {"model__n_estimators": [50, 100], "model__max_depth": [None, 6]},
        "gradient_boosting": {"model__n_estimators": [50, 100], "model__learning_rate": [0.05, 0.1]},
        "decision_tree": {"model__max_depth": [None, 4, 8]},
    },
    "regression": {
        "linear_regression": {},
        "ridge": {"model__alpha": [0.1, 1.0, 10.0]},
        "random_forest": {"model__n_estimators": [50, 100], "model__max_depth": [None, 6]},
        "gradient_boosting": {"model__n_estimators": [50, 100], "model__learning_rate": [0.05, 0.1]},
    },
}


def _resolve_model_dirs(models_dir: Union[str, Path]) -> tuple[Path, Path]:
    base = Path(models_dir)
    trained_dir = base / "trained"
    configs_dir = base / "model_configs"
    trained_dir.mkdir(parents=True, exist_ok=True)
    configs_dir.mkdir(parents=True, exist_ok=True)
    return trained_dir, configs_dir


def suggest_task_for_target(df: pd.DataFrame, target_column: str) -> Dict[str, Any]:
    """Recommend classification or regression based on target column dtype and cardinality."""
    if target_column not in df.columns:
        raise ValueError(f"Target column '{target_column}' not found.")

    series = df[target_column].dropna()
    if series.empty:
        raise ValueError(f"Target column '{target_column}' contains only missing values.")

    nunique = int(series.nunique())
    n_rows = len(series)

    if is_bool_dtype(series) or not is_numeric_dtype(series):
        return {
            "target_column": target_column,
            "recommended_task": "classification",
            "nunique": nunique,
            "reason": f"'{target_column}' is non-numeric/boolean with {nunique} distinct categories.",
        }

    # Numeric column heuristic: float with many distinct values or high cardinality integer -> regression
    is_float = pd.api.types.is_float_dtype(series)
    unique_ratio = nunique / max(n_rows, 1)
    if nunique <= 10 and not (is_float and unique_ratio > 0.4):
        return {
            "target_column": target_column,
            "recommended_task": "classification",
            "nunique": nunique,
            "reason": f"'{target_column}' has only {nunique} discrete numeric values, suitable for classification.",
        }

    return {
        "target_column": target_column,
        "recommended_task": "regression",
        "nunique": nunique,
        "reason": f"'{target_column}' is numeric with {nunique} unique values ({round(unique_ratio * 100, 1)}% distinct), suitable for regression.",
    }


def validate_target_for_task(series: pd.Series, task: str) -> None:
    """Validate that the selected ML task matches the target column's statistical properties."""
    clean = series.dropna()
    nunique = int(clean.nunique())
    if nunique < 2:
        raise ValueError(f"Target column '{series.name}' must have at least 2 distinct values.")

    if task == "classification":
        if is_numeric_dtype(clean) and not is_bool_dtype(clean):
            unique_ratio = nunique / max(len(clean), 1)
            if nunique > 15 and unique_ratio > 0.5:
                raise ValueError(
                    f"Target column '{series.name}' appears continuous ({nunique} unique numeric values across "
                    f"{len(clean)} rows) and is unsuitable for classification. Select 'regression' instead."
                )
    elif task == "regression":
        if not is_numeric_dtype(clean) or is_bool_dtype(clean):
            raise ValueError(
                f"Regression requires a numeric target column, but '{series.name}' has dtype '{series.dtype}'."
            )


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
    tune_hyperparameters: bool = False,
    cv_folds: int = 3,
) -> Dict[str, Any]:
    """Train, optionally tune, evaluate, and serialize a leakage-free Scikit-learn pipeline."""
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
        validate_target_for_task(working[target_column], task)

    if feature_columns is not None:
        missing_feats = [c for c in feature_columns if c not in working.columns]
        if missing_feats:
            raise ValueError(f"Requested feature_columns not found: {missing_feats}")
        selected_cols = [c for c in feature_columns if c != target_column]
    else:
        selected_cols = [str(c) for c in working.columns if c != target_column]

    if not selected_cols:
        raise ValueError("No feature columns available for training.")

    inferred_raw = infer_feature_types(working[selected_cols])
    if inferred_raw["datetime"]:
        working, created_dt_cols = extract_datetime_features(
            working, columns=inferred_raw["datetime"], drop_original=True
        )
        selected_cols = [c for c in selected_cols if c not in inferred_raw["datetime"]] + created_dt_cols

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
    best_params: Optional[Dict[str, Any]] = None
    best_cv_score: Optional[float] = None
    performance_chart_base64: Optional[str] = None

    if task == "classification":
        algo = (algorithm or "random_forest").strip().lower()
        if algo not in CLASSIFICATION_ALGORITHMS:
            raise ValueError(
                f"Unsupported classification algorithm '{algo}'. Supported: {list(CLASSIFICATION_ALGORITHMS)}"
            )
        y_raw = working[target_column]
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

        grid = TUNING_PARAM_GRIDS["classification"].get(algo, {})
        train_min_count = int(np.bincount(y_train).min())
        effective_cv = min(cv_folds, train_min_count)
        if tune_hyperparameters and grid and effective_cv >= 2:
            search = GridSearchCV(
                pipeline,
                param_grid=grid,
                cv=effective_cv,
                scoring="f1_weighted",
                n_jobs=1,
            )
            search.fit(X_train, y_train)
            pipeline = search.best_estimator_
            best_params = {k.replace("model__", ""): v for k, v in search.best_params_.items()}
            best_cv_score = round(float(search.best_score_), 4)
        else:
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
        performance_chart_base64 = render_ml_performance_chart(
            task_type="classification",
            y_true=y_test,
            y_pred=y_pred,
            class_labels=class_labels,
        )

    elif task == "regression":
        algo = (algorithm or "random_forest").strip().lower()
        if algo not in REGRESSION_ALGORITHMS:
            raise ValueError(
                f"Unsupported regression algorithm '{algo}'. Supported: {list(REGRESSION_ALGORITHMS)}"
            )
        y = pd.to_numeric(working[target_column], errors="raise").to_numpy(dtype=float)

        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=test_size, random_state=random_state
        )
        estimator = get_regressor(algo, random_state=random_state, hyperparams=hyperparams)
        pipeline = Pipeline(steps=[("preprocessor", preprocessor), ("model", estimator)])

        grid = TUNING_PARAM_GRIDS["regression"].get(algo, {})
        effective_cv = min(cv_folds, len(X_train))
        if tune_hyperparameters and grid and effective_cv >= 2:
            search = GridSearchCV(
                pipeline,
                param_grid=grid,
                cv=effective_cv,
                scoring="r2",
                n_jobs=1,
            )
            search.fit(X_train, y_train)
            pipeline = search.best_estimator_
            best_params = {k.replace("model__", ""): v for k, v in search.best_params_.items()}
            best_cv_score = round(float(search.best_score_), 4)
        else:
            pipeline.fit(X_train, y_train)

        y_pred = pipeline.predict(X_test)
        metrics = evaluate_regression(y_true=y_test, y_pred=y_pred)
        train_samples = len(X_train)
        test_samples = len(X_test)
        performance_chart_base64 = render_ml_performance_chart(
            task_type="regression",
            y_true=y_test,
            y_pred=y_pred,
        )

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
        performance_chart_base64 = render_ml_performance_chart(
            task_type="clustering",
            cluster_distribution=metrics.get("cluster_distribution"),
        )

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
        "tuned": bool(best_params is not None),
        "best_params": best_params,
        "best_cv_score": best_cv_score,
        "metrics": metrics,
        "feature_importances": feature_importances,
        "performance_chart_base64": performance_chart_base64,
        "artifact_path": str(artifact_path),
    }
    config_path.write_text(json.dumps(config_payload, indent=2), encoding="utf-8")
    config_payload["config_path"] = str(config_path)
    return config_payload


def compare_models(
    df: pd.DataFrame,
    task_type: str,
    target_column: Optional[str] = None,
    algorithms: Optional[Sequence[str]] = None,
    feature_columns: Optional[Sequence[str]] = None,
    test_size: float = 0.2,
    random_state: int = 42,
    n_clusters: int = 3,
    models_dir: Union[str, Path] = "models",
    tune_hyperparameters: bool = False,
) -> Dict[str, Any]:
    """Train and rank multiple algorithms on the same dataset split and return a comparison report."""
    task = task_type.strip().lower()
    if task == "classification":
        algo_list = list(algorithms) if algorithms else list(CLASSIFICATION_ALGORITHMS)
        sort_key = lambda r: r["metrics"].get("f1_weighted") or -1.0
    elif task == "regression":
        algo_list = list(algorithms) if algorithms else list(REGRESSION_ALGORITHMS)
        sort_key = lambda r: r["metrics"].get("r2") if r["metrics"].get("r2") is not None else -999.0
    elif task == "clustering":
        algo_list = list(algorithms) if algorithms else list(CLUSTERING_ALGORITHMS)
        sort_key = (
            lambda r: r["metrics"].get("silhouette_score")
            if r["metrics"].get("silhouette_score") is not None
            else -2.0
        )
    else:
        raise ValueError(f"Unsupported task_type '{task_type}'.")

    results: List[Dict[str, Any]] = []
    errors: List[Dict[str, str]] = []
    for algo in algo_list:
        try:
            res = train_model(
                df=df,
                task_type=task,
                algorithm=algo,
                target_column=target_column,
                feature_columns=feature_columns,
                test_size=test_size,
                random_state=random_state,
                n_clusters=n_clusters,
                models_dir=models_dir,
                tune_hyperparameters=tune_hyperparameters,
            )
            results.append(res)
        except Exception as exc:
            errors.append({"algorithm": algo, "error": str(exc)})

    if not results:
        raise ValueError(f"All candidate algorithms failed: {errors}")

    results.sort(key=sort_key, reverse=True)
    best = results[0]
    comparison_table = [
        {
            "rank": idx + 1,
            "model_id": r["model_id"],
            "algorithm": r["algorithm"],
            "tuned": r["tuned"],
            "best_cv_score": r["best_cv_score"],
            "metrics": r["metrics"],
            "supports_out_of_sample_prediction": r["supports_out_of_sample_prediction"],
        }
        for idx, r in enumerate(results)
    ]

    return {
        "task_type": task,
        "target_column": target_column,
        "best_model_id": best["model_id"],
        "best_algorithm": best["algorithm"],
        "best_model": best,
        "comparison": comparison_table,
        "errors": errors,
    }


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

"""Evaluation metrics for classification, regression, and clustering models."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    mean_absolute_error,
    mean_squared_error,
    precision_score,
    r2_score,
    recall_score,
    roc_auc_score,
    silhouette_score,
)


def evaluate_classification(
    y_true: Any,
    y_pred: Any,
    y_proba: Optional[np.ndarray] = None,
    labels: Optional[List[Any]] = None,
) -> Dict[str, Any]:
    """Compute standard classification metrics on held-out evaluation data."""
    y_true_arr = np.asarray(y_true)
    y_pred_arr = np.asarray(y_pred)
    unique_labels = labels if labels is not None else sorted(np.unique(np.concatenate([y_true_arr, y_pred_arr])).tolist())

    metrics: Dict[str, Any] = {
        "accuracy": round(float(accuracy_score(y_true_arr, y_pred_arr)), 4),
        "precision_weighted": round(
            float(precision_score(y_true_arr, y_pred_arr, average="weighted", zero_division=0)), 4
        ),
        "recall_weighted": round(
            float(recall_score(y_true_arr, y_pred_arr, average="weighted", zero_division=0)), 4
        ),
        "f1_weighted": round(
            float(f1_score(y_true_arr, y_pred_arr, average="weighted", zero_division=0)), 4
        ),
        "confusion_matrix": confusion_matrix(y_true_arr, y_pred_arr, labels=unique_labels).tolist(),
        "class_labels": [str(lbl) for lbl in unique_labels],
    }

    if y_proba is not None and len(unique_labels) == 2 and len(np.unique(y_true_arr)) == 2:
        try:
            pos_scores = y_proba[:, 1] if y_proba.ndim == 2 and y_proba.shape[1] >= 2 else y_proba
            metrics["roc_auc"] = round(float(roc_auc_score(y_true_arr, pos_scores)), 4)
        except Exception:
            metrics["roc_auc"] = None
    else:
        metrics["roc_auc"] = None

    return metrics


def evaluate_regression(y_true: Any, y_pred: Any) -> Dict[str, Any]:
    """Compute standard regression metrics on held-out evaluation data."""
    y_true_arr = np.asarray(y_true, dtype=float)
    y_pred_arr = np.asarray(y_pred, dtype=float)
    mse = float(mean_squared_error(y_true_arr, y_pred_arr))
    return {
        "mae": round(float(mean_absolute_error(y_true_arr, y_pred_arr)), 4),
        "mse": round(mse, 4),
        "rmse": round(float(np.sqrt(mse)), 4),
        "r2": round(float(r2_score(y_true_arr, y_pred_arr)), 4),
    }


def evaluate_clustering(
    X_transformed: np.ndarray,
    labels: np.ndarray,
    estimator: Any = None,
) -> Dict[str, Any]:
    """Compute unsupervised clustering quality metrics and cluster distribution."""
    unique_labels, counts = np.unique(labels, return_counts=True)
    non_noise_labels = [lbl for lbl in unique_labels if lbl != -1]

    sil_score: Optional[float] = None
    if len(non_noise_labels) >= 2 and len(labels) > len(unique_labels):
        try:
            sil_score = round(float(silhouette_score(X_transformed, labels)), 4)
        except Exception:
            sil_score = None

    metrics: Dict[str, Any] = {
        "n_clusters_found": int(len(non_noise_labels)),
        "noise_points": int(np.sum(labels == -1)),
        "silhouette_score": sil_score,
        "cluster_distribution": {str(int(k)): int(v) for k, v in zip(unique_labels, counts)},
    }
    if estimator is not None and hasattr(estimator, "inertia_"):
        metrics["inertia"] = round(float(estimator.inertia_), 4)
    return metrics


def extract_feature_importances(pipeline: Any, top_n: int = 15) -> List[Dict[str, Any]]:
    """Extract sorted feature importances or linear coefficient magnitudes from a fitted Pipeline."""
    if not hasattr(pipeline, "named_steps"):
        return []
    preprocessor = pipeline.named_steps.get("preprocessor")
    model = pipeline.named_steps.get("model")
    if preprocessor is None or model is None:
        return []

    try:
        feature_names = [str(name) for name in preprocessor.get_feature_names_out()]
    except Exception:
        return []

    raw_scores: Optional[np.ndarray] = None
    if hasattr(model, "feature_importances_"):
        raw_scores = np.asarray(model.feature_importances_, dtype=float)
    elif hasattr(model, "coef_"):
        coef = np.asarray(model.coef_, dtype=float)
        raw_scores = np.mean(np.abs(coef), axis=0) if coef.ndim > 1 else np.abs(coef)

    if raw_scores is None or len(raw_scores) != len(feature_names):
        return []

    paired = [
        {"feature": name, "importance": round(float(score), 6)}
        for name, score in zip(feature_names, raw_scores)
    ]
    paired.sort(key=lambda item: item["importance"], reverse=True)
    return paired[:top_n]

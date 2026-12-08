"""Model artifact loading and structured prediction generation."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Sequence, Union

import joblib
import numpy as np
import pandas as pd


def load_model_bundle(
    model_id_or_path: Union[str, Path],
    models_dir: Union[str, Path] = "models",
) -> Dict[str, Any]:
    """Load a serialized joblib model bundle by model_id or explicit file path."""
    candidate = Path(model_id_or_path)
    if candidate.exists() and candidate.is_file():
        return joblib.load(candidate)

    artifact_path = Path(models_dir) / "trained" / f"{model_id_or_path}.joblib"
    if not artifact_path.exists():
        raise FileNotFoundError(f"Model artifact not found for '{model_id_or_path}'.")
    return joblib.load(artifact_path)


def predict_from_records(
    model_id_or_path: Union[str, Path],
    records: Sequence[Dict[str, Any]],
    models_dir: Union[str, Path] = "models",
) -> Dict[str, Any]:
    """Run inference on a list of feature dictionaries using a saved model bundle."""
    if not records:
        raise ValueError("At least one input record is required for prediction.")

    bundle = load_model_bundle(model_id_or_path, models_dir=models_dir)
    if not bundle.get("supports_out_of_sample_prediction", True):
        raise ValueError(
            f"Algorithm '{bundle.get('algorithm')}' does not support out-of-sample prediction. "
            "Use KMeans for cluster assignment on new records."
        )

    required_features: List[str] = bundle["feature_columns"]
    for idx, rec in enumerate(records):
        if not isinstance(rec, dict):
            raise ValueError(f"Record at index {idx} must be a JSON object/dictionary.")
        missing = [feat for feat in required_features if feat not in rec]
        if missing:
            raise ValueError(f"Record at index {idx} is missing required features: {missing}")

    input_df = pd.DataFrame(list(records))[required_features]
    pipeline = bundle["pipeline"]
    task_type = bundle["task_type"]
    raw_preds = pipeline.predict(input_df)

    probabilities: np.ndarray | None = None
    if task_type == "classification" and hasattr(pipeline, "predict_proba"):
        try:
            probabilities = pipeline.predict_proba(input_df)
        except Exception:
            probabilities = None

    class_labels: List[str] | None = bundle.get("class_labels")
    predictions: List[Dict[str, Any]] = []

    for idx, pred_val in enumerate(raw_preds):
        entry: Dict[str, Any] = {"row_index": idx}
        if task_type == "classification":
            pred_int = int(pred_val)
            decoded_label = (
                class_labels[pred_int]
                if class_labels and 0 <= pred_int < len(class_labels)
                else str(pred_val)
            )
            entry["prediction"] = decoded_label
            if probabilities is not None:
                row_probs = probabilities[idx]
                entry["confidence"] = round(float(np.max(row_probs)), 4)
                if class_labels and len(class_labels) == len(row_probs):
                    entry["class_probabilities"] = {
                        lbl: round(float(p), 4) for lbl, p in zip(class_labels, row_probs)
                    }
        elif task_type == "regression":
            entry["prediction"] = round(float(pred_val), 4)
        else:
            entry["prediction"] = int(pred_val)

        predictions.append(entry)

    return {
        "model_id": bundle["model_id"],
        "task_type": task_type,
        "algorithm": bundle["algorithm"],
        "target_column": bundle.get("target_column"),
        "feature_columns": required_features,
        "count": len(predictions),
        "predictions": predictions,
    }

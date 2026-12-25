"""Risk, confidence, and uncertainty assessment for multimodal decision support."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def assess_uncertainty_and_risk(
    eda_summary: Optional[Dict[str, Any]] = None,
    model_info: Optional[Dict[str, Any]] = None,
    prediction_result: Optional[Dict[str, Any]] = None,
    nlp_result: Optional[Dict[str, Any]] = None,
    vision_result: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Evaluate analytical reliability, model confidence, and explicit limitations across modalities."""
    risk_flags: List[Dict[str, str]] = []
    limitations: List[str] = [
        "Statistical and machine learning outputs reflect patterns in the provided dataset and are not guaranteed future outcomes.",
        "Correlation findings do not establish causal relationships without controlled experimentation or domain validation.",
    ]

    confidence_score: Optional[float] = None
    confidence_basis = "No predictive model outputs supplied."

    if eda_summary:
        overview = eda_summary.get("overview", {})
        rows = overview.get("rows", 0)
        missing_pct = eda_summary.get("missing_values", {}).get("overall_missing_percentage", 0.0)
        dup_rows = overview.get("duplicate_rows", 0)

        if rows < 50:
            risk_flags.append(
                {
                    "category": "sample_size",
                    "severity": "high",
                    "detail": f"Dataset has only {rows} rows; statistical estimates and model generalization may have high variance.",
                }
            )
            limitations.append(
                f"Small sample size ({rows} rows) increases variance in summary statistics and test metrics."
            )
        if missing_pct > 5.0:
            risk_flags.append(
                {
                    "category": "data_completeness",
                    "severity": "medium" if missing_pct < 20.0 else "high",
                    "detail": f"Overall missing value rate is {missing_pct}%, which can bias imputed distributions.",
                }
            )
        if dup_rows > 0:
            risk_flags.append(
                {
                    "category": "duplicate_records",
                    "severity": "low",
                    "detail": f"Detected {dup_rows} duplicate rows that could inflate evaluation scores if uncleaned.",
                }
            )

    if model_info:
        task_type = model_info.get("task_type")
        metrics = model_info.get("metrics", {})
        test_samples = model_info.get("test_samples", 0)

        if task_type == "classification":
            f1 = metrics.get("f1_weighted")
            if f1 is not None:
                confidence_score = round(float(f1), 4)
                confidence_basis = f"Held-out weighted F1 score ({f1}) across {test_samples} test sample(s)."
                if f1 < 0.7:
                    risk_flags.append(
                        {
                            "category": "model_performance",
                            "severity": "high",
                            "detail": f"Classification F1 score is {f1}, indicating notable misclassification risk.",
                        }
                    )
        elif task_type == "regression":
            r2 = metrics.get("r2")
            if r2 is not None:
                confidence_score = round(max(0.0, min(1.0, float(r2))), 4)
                confidence_basis = f"Held-out R² score ({r2}) across {test_samples} test sample(s)."
                if r2 < 0.6:
                    risk_flags.append(
                        {
                            "category": "model_fit",
                            "severity": "high",
                            "detail": f"Regression R² is {r2}, meaning substantial target variance remains unexplained.",
                        }
                    )
        elif task_type == "clustering":
            sil = metrics.get("silhouette_score")
            if sil is not None:
                confidence_score = round(max(0.0, min(1.0, (float(sil) + 1.0) / 2.0)), 4)
                confidence_basis = f"Cluster separation silhouette score ({sil})."
                if sil < 0.25:
                    risk_flags.append(
                        {
                            "category": "cluster_overlap",
                            "severity": "medium",
                            "detail": f"Silhouette score is {sil}, suggesting overlapping cluster boundaries.",
                        }
                    )

        if test_samples and test_samples < 15:
            limitations.append(
                f"Evaluation metrics were measured on only {test_samples} held-out rows; validate on a larger holdout set before operational use."
            )

    if prediction_result and prediction_result.get("predictions"):
        confs = [
            p["confidence"]
            for p in prediction_result["predictions"]
            if isinstance(p, dict) and p.get("confidence") is not None
        ]
        if confs:
            avg_pred_conf = round(sum(confs) / len(confs), 4)
            confidence_score = avg_pred_conf
            confidence_basis = f"Mean predicted class probability ({avg_pred_conf}) across {len(confs)} record(s)."
            low_conf = [c for c in confs if c < 0.6]
            if low_conf:
                risk_flags.append(
                    {
                        "category": "prediction_uncertainty",
                        "severity": "medium",
                        "detail": f"{len(low_conf)} of {len(confs)} prediction(s) have confidence below 0.60.",
                    }
                )

    if nlp_result and nlp_result.get("sentiment"):
        sent = nlp_result["sentiment"]
        if sent.get("label") == "negative":
            risk_flags.append(
                {
                    "category": "negative_text_sentiment",
                    "severity": "medium",
                    "detail": (
                        f"Text analysis indicates negative sentiment (confidence {sent.get('confidence', 'N/A')}) "
                        "which may signal customer dissatisfaction or market headwinds."
                    ),
                }
            )
        if sent.get("fallback_reason"):
            limitations.append(str(sent["fallback_reason"]))

    if vision_result:
        pd_res = vision_result.get("plant_disease") or {}
        if pd_res.get("status") == "uncertain":
            risk_flags.append(
                {
                    "category": "uncertain_plant_disease",
                    "severity": "medium",
                    "detail": pd_res.get("message") or "Plant disease prediction confidence was below calibrated threshold.",
                }
            )
        elif pd_res.get("status") == "completed" and not pd_res.get("is_healthy"):
            risk_flags.append(
                {
                    "category": "plant_disease_detected",
                    "severity": "medium",
                    "detail": (
                        f"Detected {pd_res.get('plant_species')} — {pd_res.get('disease_name')} "
                        f"(confidence {pd_res.get('confidence')}). Confirm with field scouting."
                    ),
                }
            )
        cls_res = vision_result.get("classification") or {}
        if cls_res.get("status") == "pretrained_model_required":
            limitations.append(
                "Visual semantic labels were skipped because pretrained vision weights were unavailable."
            )
        top_preds = cls_res.get("predictions") or []
        if top_preds and top_preds[0].get("confidence", 1.0) < 0.35 and pd_res.get("status") != "completed":
            risk_flags.append(
                {
                    "category": "low_visual_confidence",
                    "severity": "medium",
                    "detail": (
                        f"Top image classification '{top_preds[0].get('label')}' has low confidence "
                        f"({top_preds[0].get('confidence')}); review visual evidence manually."
                    ),
                }
            )

    overall_risk = "low"
    if any(r["severity"] == "high" for r in risk_flags):
        overall_risk = "high"
    elif any(r["severity"] == "medium" for r in risk_flags):
        overall_risk = "medium"

    return {
        "overall_risk_level": overall_risk,
        "confidence_score": confidence_score,
        "confidence_basis": confidence_basis,
        "risk_flags": risk_flags,
        "limitations": list(dict.fromkeys(limitations)),
    }

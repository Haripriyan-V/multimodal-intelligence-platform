"""Rule-based recommendation engine grounded in EDA, ML, NLP, Vision, and domain evidence."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def generate_recommendations(
    eda_summary: Optional[Dict[str, Any]] = None,
    model_info: Optional[Dict[str, Any]] = None,
    prediction_result: Optional[Dict[str, Any]] = None,
    context_goal: Optional[str] = None,
    nlp_result: Optional[Dict[str, Any]] = None,
    vision_result: Optional[Dict[str, Any]] = None,
    domain_analysis: Optional[Dict[str, Any]] = None,
    model_comparison: Optional[Dict[str, Any]] = None,
) -> List[Dict[str, Any]]:
    """Generate prioritized, evidence-backed rule-based recommendations across modalities."""
    recommendations: List[Dict[str, Any]] = []

    if eda_summary:
        overview = eda_summary.get("overview", {})
        missing = eda_summary.get("missing_values", {})
        cols_missing = missing.get("columns_with_missing", [])
        dup_rows = overview.get("duplicate_rows", 0)
        strong_corrs = eda_summary.get("correlations", {}).get("strong_correlations", [])
        outliers = eda_summary.get("outliers", {})

        if cols_missing:
            recommendations.append(
                {
                    "id": "REC-DATA-MISSING",
                    "priority": "high",
                    "category": "data_quality",
                    "title": "Address Missing Values Before Downstream Modeling",
                    "action": (
                        f"Clean or impute missing values in {len(cols_missing)} column(s) "
                        f"({', '.join(cols_missing[:5])}) using median/mode or domain-specific imputation."
                    ),
                    "evidence": {
                        "overall_missing_percentage": missing.get("overall_missing_percentage"),
                        "affected_columns": cols_missing,
                    },
                }
            )

        if dup_rows > 0:
            recommendations.append(
                {
                    "id": "REC-DATA-DEDUP",
                    "priority": "medium",
                    "category": "data_quality",
                    "title": "Remove Duplicate Records",
                    "action": f"Deduplicate {dup_rows} repeated row(s) to prevent over-counting and train/test leakage.",
                    "evidence": {"duplicate_rows": dup_rows, "total_rows": overview.get("rows")},
                }
            )

        high_outlier_cols = [
            col for col, info in outliers.items() if info.get("outlier_percentage", 0.0) >= 5.0
        ]
        if high_outlier_cols:
            recommendations.append(
                {
                    "id": "REC-DATA-OUTLIERS",
                    "priority": "medium",
                    "category": "statistical_insight",
                    "title": "Review Extreme Values in Skewed Numeric Features",
                    "action": (
                        f"Inspect IQR outliers in {', '.join(high_outlier_cols[:4])}; consider IQR capping "
                        "or log transformation before linear modeling."
                    ),
                    "evidence": {col: outliers[col] for col in high_outlier_cols[:4]},
                }
            )

        if strong_corrs:
            top_pair = strong_corrs[0]
            recommendations.append(
                {
                    "id": "REC-EDA-CORR",
                    "priority": "medium",
                    "category": "feature_relationship",
                    "title": "Leverage Strong Feature Relationships & Check Multicollinearity",
                    "action": (
                        f"'{top_pair['feature_a']}' and '{top_pair['feature_b']}' exhibit a "
                        f"{top_pair['direction']} {top_pair['strength']} correlation ({top_pair['correlation']}). "
                        "Use this relationship for feature selection or multicollinearity checks."
                    ),
                    "evidence": {"top_correlations": strong_corrs[:3]},
                }
            )

    if model_comparison and model_comparison.get("summary"):
        recommendations.append(
            {
                "id": "REC-ML-COMPARE",
                "priority": "medium",
                "category": "model_selection",
                "title": "Adopt Top-Ranked Model from Benchmark Comparison",
                "action": model_comparison["summary"],
                "evidence": {
                    "best_model_id": model_comparison.get("best_model_id"),
                    "best_algorithm": model_comparison.get("best_algorithm"),
                },
            }
        )

    if model_info:
        task = model_info.get("task_type")
        algo = model_info.get("algorithm")
        metrics = model_info.get("metrics", {})
        importances = model_info.get("feature_importances", [])

        if importances:
            top_drivers = importances[:3]
            driver_names = ", ".join(item["feature"] for item in top_drivers)
            recommendations.append(
                {
                    "id": "REC-ML-DRIVERS",
                    "priority": "high",
                    "category": "model_explainability",
                    "title": "Focus Operational Decisions on Top Predictive Drivers",
                    "action": (
                        f"The {algo} {task} model relies most heavily on: {driver_names}. "
                        "Prioritize monitoring and data accuracy for these attributes."
                    ),
                    "evidence": {"top_feature_importances": top_drivers},
                }
            )

        if task == "classification" and (metrics.get("f1_weighted") or 0) < 0.75:
            recommendations.append(
                {
                    "id": "REC-ML-IMPROVE-CLS",
                    "priority": "high",
                    "category": "model_governance",
                    "title": "Improve Classification Discriminative Power",
                    "action": (
                        f"Current weighted F1 ({metrics.get('f1_weighted')}) is below 0.75. "
                        "Collect additional labeled samples, enable GridSearchCV tuning, or compare Gradient Boosting."
                    ),
                    "evidence": metrics,
                }
            )
        elif task == "regression" and (metrics.get("r2") or 0) < 0.7:
            recommendations.append(
                {
                    "id": "REC-ML-IMPROVE-REG",
                    "priority": "high",
                    "category": "model_governance",
                    "title": "Reduce Regression Prediction Error",
                    "action": (
                        f"Current R² ({metrics.get('r2')}) and RMSE ({metrics.get('rmse')}) suggest moderate fit. "
                        "Engineer domain interaction features or test ensemble regressors."
                    ),
                    "evidence": metrics,
                }
            )

    if prediction_result and prediction_result.get("predictions"):
        preds = prediction_result["predictions"]
        low_conf_rows = [
            p["row_index"]
            for p in preds
            if p.get("confidence") is not None and p["confidence"] < 0.65
        ]
        if low_conf_rows:
            recommendations.append(
                {
                    "id": "REC-PRED-REVIEW",
                    "priority": "high",
                    "category": "human_in_the_loop",
                    "title": "Escalate Low-Confidence Predictions for Human Review",
                    "action": (
                        f"Row index(es) {low_conf_rows[:10]} produced confidence below 0.65. "
                        "Require manual verification before acting on these predictions."
                    ),
                    "evidence": {"low_confidence_rows": low_conf_rows, "threshold": 0.65},
                }
            )
        else:
            recommendations.append(
                {
                    "id": "REC-PRED-ACTION",
                    "priority": "medium",
                    "category": "prediction_synthesis",
                    "title": "Operationalize Predictions with Periodic Monitoring",
                    "action": (
                        f"Generated {len(preds)} prediction(s) using {prediction_result.get('algorithm')}. "
                        "Log outcomes over time to verify real-world calibration and detect drift."
                    ),
                    "evidence": {
                        "prediction_count": len(preds),
                        "sample_prediction": preds[0],
                    },
                }
            )

    if nlp_result:
        sent = nlp_result.get("sentiment") or {}
        if sent.get("label") == "negative":
            recommendations.append(
                {
                    "id": "REC-NLP-SENTIMENT",
                    "priority": "high",
                    "category": "textual_intelligence",
                    "title": "Investigate Negative Sentiment Drivers in Text Input",
                    "action": (
                        f"Text sentiment is negative (confidence {sent.get('confidence')}). "
                        "Cross-reference negative keywords and extracted entities against tabular KPIs."
                    ),
                    "evidence": {
                        "negative_matches": sent.get("negative_matches", [])[:8],
                        "entity_counts": nlp_result.get("ner", {}).get("entity_counts"),
                    },
                }
            )
        elif sent.get("label") == "positive":
            recommendations.append(
                {
                    "id": "REC-NLP-POSITIVE",
                    "priority": "low",
                    "category": "textual_intelligence",
                    "title": "Monitor Positive Textual Themes & Named Entities",
                    "action": (
                        f"Text sentiment is positive (confidence {sent.get('confidence')}). "
                        "Preserve positive operational drivers identified in extracted keywords."
                    ),
                    "evidence": {"positive_matches": sent.get("positive_matches", [])[:8]},
                }
            )

    if vision_result:
        pd_res = vision_result.get("plant_disease") or {}
        det = vision_result.get("object_detection") or {}
        cls_res = vision_result.get("classification") or {}
        if pd_res.get("status") == "completed" and pd_res.get("is_plant_leaf"):
            pd_recs = pd_res.get("recommendations") or {}
            guidance = (pd_recs.get("treatment_guidance") or [])[:2]
            recommendations.append(
                {
                    "id": "REC-CV-PLANT-DISEASE",
                    "priority": "low" if pd_res.get("is_healthy") else "high",
                    "category": "plant_health",
                    "title": f"Plant Leaf Assessment: {pd_res.get('plant_species')} — {pd_res.get('disease_name')}",
                    "action": (
                        f"Plant disease model classified '{pd_res.get('plant_species')}' as "
                        f"'{pd_res.get('disease_name')}' (confidence {pd_res.get('confidence')}). "
                        + (" ".join(guidance) if guidance else "")
                    ).strip(),
                    "evidence": {
                        "plant_species": pd_res.get("plant_species"),
                        "disease_name": pd_res.get("disease_name"),
                        "confidence": pd_res.get("confidence"),
                    },
                }
            )
        if det.get("detection_count", 0) > 0:
            recommendations.append(
                {
                    "id": "REC-CV-OBJECTS",
                    "priority": "medium",
                    "category": "visual_intelligence",
                    "title": "Incorporate Detected Visual Objects into Context Review",
                    "action": (
                        f"Object detection identified {det['detection_count']} object(s): "
                        f"{det.get('class_counts', {})}."
                    ),
                    "evidence": {"class_counts": det.get("class_counts")},
                }
            )
        elif cls_res.get("predictions") and pd_res.get("status") != "completed":
            top_v = cls_res["predictions"][0]
            recommendations.append(
                {
                    "id": "REC-CV-CLASS",
                    "priority": "medium",
                    "category": "visual_intelligence",
                    "title": "Validate Top Visual Classification Category",
                    "action": (
                        f"Top visual category predicted as '{top_v['label']}' "
                        f"(confidence {top_v['confidence']}). Verify domain alignment."
                    ),
                    "evidence": {"top_predictions": cls_res["predictions"][:3]},
                }
            )

    for insight in (domain_analysis or {}).get("insights", []):
        if insight.get("domain") in {"financial_market_analytics", "business_intelligence"}:
            recommendations.append(
                {
                    "id": f"REC-DOMAIN-{insight['domain'].upper()}",
                    "priority": "medium",
                    "category": insight["domain"],
                    "title": insight["title"],
                    "action": insight["detail"],
                    "evidence": insight.get("evidence", {}),
                }
            )

    if not recommendations:
        recommendations.append(
            {
                "id": "REC-BASELINE",
                "priority": "low",
                "category": "workflow",
                "title": "Supply Dataset EDA, Model Outputs, Text, or Visual Inputs for Deeper Synthesis",
                "action": (
                    "Run Exploratory Data Analysis, train an ML model, or attach NLP/Vision inputs "
                    "to unlock quantitative recommendations."
                    + (f" Current goal: {context_goal}" if context_goal else "")
                ),
                "evidence": {},
            }
        )

    priority_order = {"high": 0, "medium": 1, "low": 2}
    recommendations.sort(key=lambda r: priority_order.get(r["priority"], 3))
    return recommendations

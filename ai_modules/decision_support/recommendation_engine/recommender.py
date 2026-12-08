"""Rule-based recommendation engine grounded in EDA and ML evidence."""

from __future__ import annotations

from typing import Any, Dict, List, Optional


def generate_recommendations(
    eda_summary: Optional[Dict[str, Any]] = None,
    model_info: Optional[Dict[str, Any]] = None,
    prediction_result: Optional[Dict[str, Any]] = None,
    context_goal: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Generate prioritized, evidence-backed rule-based recommendations."""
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
                        f"Inspect IQR outliers in {', '.join(high_outlier_cols[:4])}; consider robust scaling "
                        "or winsorization before linear modeling."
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
                        "Collect additional labeled samples, tune hyperparameters, or compare Gradient Boosting."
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

    if not recommendations:
        recommendations.append(
            {
                "id": "REC-BASELINE",
                "priority": "low",
                "category": "workflow",
                "title": "Supply Dataset EDA or Trained Model Outputs for Deeper Synthesis",
                "action": (
                    "Run Exploratory Data Analysis and train/apply an ML model to unlock "
                    "quantitative feature-driver and risk recommendations."
                    + (f" Current goal: {context_goal}" if context_goal else "")
                ),
                "evidence": {},
            }
        )

    priority_order = {"high": 0, "medium": 1, "low": 2}
    recommendations.sort(key=lambda r: priority_order.get(r["priority"], 3))
    return recommendations

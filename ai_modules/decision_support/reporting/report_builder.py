"""Decision report formatting and synthesis engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ai_modules.decision_support.recommendation_engine.recommender import generate_recommendations
from ai_modules.decision_support.risk_analysis.risk_assessor import assess_uncertainty_and_risk


def build_decision_report(
    dataset_name: Optional[str] = None,
    eda_summary: Optional[Dict[str, Any]] = None,
    model_info: Optional[Dict[str, Any]] = None,
    prediction_result: Optional[Dict[str, Any]] = None,
    context_goal: Optional[str] = None,
) -> Dict[str, Any]:
    """Synthesize EDA insights, ML evaluation, and predictions into an explainable decision report."""
    recommendations = generate_recommendations(
        eda_summary=eda_summary,
        model_info=model_info,
        prediction_result=prediction_result,
        context_goal=context_goal,
    )
    risk_assessment = assess_uncertainty_and_risk(
        eda_summary=eda_summary,
        model_info=model_info,
        prediction_result=prediction_result,
    )

    evidence_summary: Dict[str, Any] = {}
    if eda_summary:
        overview = eda_summary.get("overview", {})
        evidence_summary["dataset"] = {
            "name": dataset_name or "uploaded_dataset",
            "rows": overview.get("rows"),
            "columns": overview.get("columns"),
            "duplicate_rows": overview.get("duplicate_rows"),
            "overall_missing_percentage": eda_summary.get("missing_values", {}).get(
                "overall_missing_percentage"
            ),
            "strong_correlations": eda_summary.get("correlations", {}).get("strong_correlations", [])[:5],
        }
    if model_info:
        evidence_summary["model"] = {
            "model_id": model_info.get("model_id"),
            "task_type": model_info.get("task_type"),
            "algorithm": model_info.get("algorithm"),
            "target_column": model_info.get("target_column"),
            "metrics": model_info.get("metrics"),
            "top_feature_importances": model_info.get("feature_importances", [])[:5],
        }
    if prediction_result:
        evidence_summary["predictions"] = {
            "count": prediction_result.get("count"),
            "items": prediction_result.get("predictions", [])[:10],
        }

    # Build human-readable Markdown summary
    md_lines: List[str] = [
        f"# Decision Support Report ({dataset_name or 'Multimodal Analysis'})",
        "",
        f"- **Generated:** {datetime.now(timezone.utc).isoformat()}",
        f"- **Overall Risk Level:** {risk_assessment['overall_risk_level'].upper()}",
        f"- **Model Confidence Basis:** {risk_assessment['confidence_basis']}",
    ]
    if context_goal:
        md_lines.append(f"- **Decision Context:** {context_goal}")

    md_lines.extend(["", "## Prioritized Recommendations", ""])
    for rec in recommendations:
        md_lines.append(f"- **[{rec['priority'].upper()}] {rec['title']}:** {rec['action']}")

    md_lines.extend(["", "## Limitations & Uncertainty", ""])
    for lim in risk_assessment["limitations"]:
        md_lines.append(f"- {lim}")

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": dataset_name,
        "context_goal": context_goal,
        "confidence_score": risk_assessment["confidence_score"],
        "confidence_basis": risk_assessment["confidence_basis"],
        "overall_risk_level": risk_assessment["overall_risk_level"],
        "recommendations": recommendations,
        "risk_flags": risk_assessment["risk_flags"],
        "limitations": risk_assessment["limitations"],
        "supporting_evidence": evidence_summary,
        "markdown_report": "\n".join(md_lines),
    }

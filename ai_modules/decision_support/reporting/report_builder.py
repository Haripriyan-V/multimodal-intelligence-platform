"""Decision report formatting and multimodal synthesis engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ai_modules.decision_support.decision_models.comparator import compare_model_decisions
from ai_modules.decision_support.predictive_analytics.domain_analyzer import analyze_domain_signals
from ai_modules.decision_support.recommendation_engine.recommender import generate_recommendations
from ai_modules.decision_support.risk_analysis.risk_assessor import assess_uncertainty_and_risk


def build_decision_report(
    dataset_name: Optional[str] = None,
    eda_summary: Optional[Dict[str, Any]] = None,
    model_info: Optional[Dict[str, Any]] = None,
    prediction_result: Optional[Dict[str, Any]] = None,
    context_goal: Optional[str] = None,
    nlp_result: Optional[Dict[str, Any]] = None,
    vision_result: Optional[Dict[str, Any]] = None,
    model_comparison_raw: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Synthesize tabular, ML, NLP, Vision, and domain signals into an explainable report."""
    domain_analysis = analyze_domain_signals(eda_summary=eda_summary, nlp_result=nlp_result)
    model_comparison = (
        compare_model_decisions(model_comparison_raw) if model_comparison_raw else None
    )

    recommendations = generate_recommendations(
        eda_summary=eda_summary,
        model_info=model_info,
        prediction_result=prediction_result,
        context_goal=context_goal,
        nlp_result=nlp_result,
        vision_result=vision_result,
        domain_analysis=domain_analysis,
        model_comparison=model_comparison,
    )
    risk_assessment = assess_uncertainty_and_risk(
        eda_summary=eda_summary,
        model_info=model_info,
        prediction_result=prediction_result,
        nlp_result=nlp_result,
        vision_result=vision_result,
    )

    limitations = list(
        dict.fromkeys(
            risk_assessment["limitations"] + domain_analysis.get("disclaimers", [])
        )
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
    if model_comparison:
        evidence_summary["model_comparison"] = model_comparison
    if prediction_result:
        evidence_summary["predictions"] = {
            "count": prediction_result.get("count"),
            "items": prediction_result.get("predictions", [])[:10],
        }
    if nlp_result:
        evidence_summary["nlp"] = {
            "sentiment": nlp_result.get("sentiment", {}).get("label"),
            "sentiment_confidence": nlp_result.get("sentiment", {}).get("confidence"),
            "entity_counts": nlp_result.get("ner", {}).get("entity_counts"),
        }
    if vision_result:
        evidence_summary["vision"] = {
            "top_classification": (vision_result.get("classification") or {}).get("predictions", [])[:3],
            "detected_objects": (vision_result.get("object_detection") or {}).get("class_counts"),
            "segmentation_summary": (vision_result.get("segmentation") or {}).get("summary"),
        }

    historical_data_summary: Dict[str, Any] = {
        "kind": "historical_observations",
        "dataset": evidence_summary.get("dataset"),
        "nlp_observations": evidence_summary.get("nlp"),
        "vision_observations": evidence_summary.get("vision"),
        "domain_signals": domain_analysis.get("insights", []),
    }
    model_predictions_summary: Dict[str, Any] = {
        "kind": "statistical_estimates_not_guaranteed",
        "model": evidence_summary.get("model"),
        "model_comparison": evidence_summary.get("model_comparison"),
        "predictions": evidence_summary.get("predictions"),
    }

    md_lines: List[str] = [
        f"# Decision Support Report ({dataset_name or 'Multimodal Analysis'})",
        "",
        f"- **Generated:** {datetime.now(timezone.utc).isoformat()}",
        f"- **Overall Risk Level:** {risk_assessment['overall_risk_level'].upper()}",
        f"- **Model Confidence Basis:** {risk_assessment['confidence_basis']}",
    ]
    if domain_analysis["detected_domains"]:
        md_lines.append(
            f"- **Detected Domains:** {', '.join(domain_analysis['detected_domains'])}"
        )
    if context_goal:
        md_lines.append(f"- **Decision Context:** {context_goal}")

    md_lines.extend(["", "## 1. Historical Data & Observed Signals", ""])
    if evidence_summary.get("dataset"):
        ds = evidence_summary["dataset"]
        md_lines.append(
            f"- **Historical Dataset (`{ds['name']}`):** {ds['rows']} rows, {ds['columns']} columns, "
            f"{ds['overall_missing_percentage']}% missing cells, {ds['duplicate_rows']} duplicate row(s)."
        )
    if evidence_summary.get("nlp"):
        nlp_ev = evidence_summary["nlp"]
        md_lines.append(
            f"- **Observed Text Signal:** Sentiment `{nlp_ev.get('sentiment')}` "
            f"(confidence {nlp_ev.get('sentiment_confidence')})."
        )
    if evidence_summary.get("vision"):
        md_lines.append("- **Observed Visual Signal:** Computer vision analysis attached.")
    if not any(
        (evidence_summary.get("dataset"), evidence_summary.get("nlp"), evidence_summary.get("vision"))
    ):
        md_lines.append("- No historical dataset, text, or visual inputs were supplied.")

    md_lines.extend(["", "## 2. Model Predictions & Estimates (Not Guaranteed Outcomes)", ""])
    if evidence_summary.get("model"):
        m_ev = evidence_summary["model"]
        md_lines.append(
            f"- **Trained Model (`{m_ev['model_id']}`):** {m_ev['task_type']} via {m_ev['algorithm']} "
            f"predicting `{m_ev.get('target_column') or 'clusters'}`."
        )
    if evidence_summary.get("predictions"):
        p_ev = evidence_summary["predictions"]
        md_lines.append(
            f"- **Generated Estimates ({p_ev.get('count', 0)} record(s)):** "
            f"{p_ev.get('items', [])[:3]}"
        )
    if not evidence_summary.get("model") and not evidence_summary.get("predictions"):
        md_lines.append("- No predictive model outputs were supplied.")

    md_lines.extend(["", "## 3. Prioritized Recommendations", ""])
    for rec in recommendations:
        md_lines.append(f"- **[{rec['priority'].upper()}] {rec['title']}:** {rec['action']}")

    md_lines.extend(["", "## 4. Limitations, Risks & Uncertainty", ""])
    for lim in limitations:
        md_lines.append(f"- {lim}")

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": dataset_name,
        "context_goal": context_goal,
        "detected_domains": domain_analysis["detected_domains"],
        "confidence_score": risk_assessment["confidence_score"],
        "confidence_basis": risk_assessment["confidence_basis"],
        "overall_risk_level": risk_assessment["overall_risk_level"],
        "historical_data_summary": historical_data_summary,
        "model_predictions_summary": model_predictions_summary,
        "recommendations": recommendations,
        "risk_flags": risk_assessment["risk_flags"],
        "limitations": limitations,
        "supporting_evidence": evidence_summary,
        "markdown_report": "\n".join(md_lines),
    }

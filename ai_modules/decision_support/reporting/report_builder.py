"""Decision report formatting and multimodal synthesis engine."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Sequence

from ai_modules.decision_support.decision_models.comparator import (
    compare_model_decisions,
    evaluate_decision_alternatives,
)
from ai_modules.decision_support.predictive_analytics.domain_analyzer import analyze_domain_signals
from ai_modules.decision_support.recommendation_engine.recommender import generate_recommendations
from ai_modules.decision_support.risk_analysis.risk_assessor import assess_uncertainty_and_risk


def _identify_problems_and_opportunities(
    eda_summary: Optional[Dict[str, Any]],
    model_info: Optional[Dict[str, Any]],
    nlp_result: Optional[Dict[str, Any]],
    vision_result: Optional[Dict[str, Any]],
    risk_flags: List[Dict[str, str]],
    context_goal: Optional[str],
) -> tuple[List[str], List[str]]:
    problems: List[str] = []
    opportunities: List[str] = []

    if context_goal:
        problems.append(f"Primary decision focus: {context_goal}.")
    for rf in risk_flags:
        problems.append(f"[{rf.get('severity', 'medium').upper()}] {rf.get('detail')}")

    pd_res = (vision_result or {}).get("plant_disease") or {}
    if pd_res.get("status") == "completed":
        if pd_res.get("is_healthy"):
            opportunities.append(
                f"Verified healthy {pd_res.get('plant_species')} foliage ({pd_res.get('confidence')} confidence); maintain preventive routine."
            )
        else:
            problems.append(
                f"Detected {pd_res.get('plant_species')} — {pd_res.get('disease_name')} ({pd_res.get('confidence')} confidence)."
            )

    if model_info:
        m = model_info.get("metrics", {})
        f1 = m.get("f1_weighted")
        r2 = m.get("r2")
        if f1 is not None and f1 >= 0.8:
            opportunities.append(
                f"Strong classification performance (weighted F1 = {f1}) supports reliable triage when paired with human review."
            )
        if r2 is not None and r2 >= 0.75:
            opportunities.append(
                f"Solid regression fit (R² = {r2}) captures key numeric drivers for scenario planning."
            )

    if nlp_result and (nlp_result.get("sentiment") or {}).get("label") == "positive":
        opportunities.append(
            f"Positive text sentiment ({nlp_result['sentiment'].get('confidence')}) highlights practices worth scaling."
        )

    if eda_summary:
        corrs = eda_summary.get("correlations", {}).get("strong_correlations", [])
        if corrs:
            top = corrs[0]
            opportunities.append(
                f"Strong {top['direction']} relationship between '{top['feature_a']}' and '{top['feature_b']}' ({top['correlation']}) can inform targeted interventions."
            )

    if not problems:
        problems.append("No critical operational or data-quality anomalies flagged across supplied evidence.")
    if not opportunities:
        opportunities.append("Attach additional historical datasets, trained models, or domain inputs to uncover optimization levers.")

    return list(dict.fromkeys(problems)), list(dict.fromkeys(opportunities))


def build_decision_report(
    dataset_name: Optional[str] = None,
    eda_summary: Optional[Dict[str, Any]] = None,
    model_info: Optional[Dict[str, Any]] = None,
    prediction_result: Optional[Dict[str, Any]] = None,
    context_goal: Optional[str] = None,
    nlp_result: Optional[Dict[str, Any]] = None,
    vision_result: Optional[Dict[str, Any]] = None,
    model_comparison_raw: Optional[Dict[str, Any]] = None,
    priorities: Optional[Sequence[str]] = None,
    alternatives: Optional[Sequence[str]] = None,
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

    # Enrich each recommendation with explicit reasoning and expected outcome framing
    for rec in recommendations:
        cat = rec.get("category", "analytics")
        ev = rec.get("evidence") or {}
        if "reasoning" not in rec:
            rec["reasoning"] = (
                f"Triggered by {cat.replace('_', ' ')} evidence ({list(ev.keys())[:3] or 'attached context'}) "
                f"with {rec.get('priority', 'medium')} priority."
            )
        if "expected_outcome" not in rec:
            rec["expected_outcome"] = (
                "Supports more reliable downstream decisions and risk reduction; outcomes are not guaranteed and require human oversight."
            )

    alternatives_comparison = evaluate_decision_alternatives(
        priorities=priorities,
        custom_alternatives=alternatives,
        detected_domains=domain_analysis["detected_domains"],
        eda_summary=eda_summary,
        model_info=model_info,
        vision_result=vision_result,
        nlp_result=nlp_result,
        model_comparison=model_comparison,
    )
    problem_identification, opportunities = _identify_problems_and_opportunities(
        eda_summary=eda_summary,
        model_info=model_info,
        nlp_result=nlp_result,
        vision_result=vision_result,
        risk_flags=risk_assessment["risk_flags"],
        context_goal=context_goal,
    )

    limitations = list(
        dict.fromkeys(
            risk_assessment["limitations"]
            + domain_analysis.get("disclaimers", [])
            + [
                "Decision Support recommendations assist human decision-makers and distinguish statistical predictions from guaranteed outcomes."
            ]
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
        pd_res = vision_result.get("plant_disease") or {}
        evidence_summary["vision"] = {
            "plant_disease": {
                "status": pd_res.get("status"),
                "plant_species": pd_res.get("plant_species"),
                "disease_name": pd_res.get("disease_name"),
                "confidence": pd_res.get("confidence"),
            }
            if pd_res
            else None,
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
        f"- **Decision Priorities:** {', '.join(alternatives_comparison['priorities'])}",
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

    md_lines.extend(["", "## 3. Alternatives Comparison", ""])
    for alt in alternatives_comparison["alternatives"]:
        md_lines.append(
            f"- **{alt['name']} (Score: {alt['weighted_score']}):** {alt['description']}"
        )

    md_lines.extend(["", "## 4. Prioritized Recommendations", ""])
    for rec in recommendations:
        md_lines.append(
            f"- **[{rec['priority'].upper()}] {rec['title']}:** {rec['action']} *(Why: {rec['reasoning']})*"
        )

    md_lines.extend(["", "## 5. Opportunities, Risks & Limitations", ""])
    for opp in opportunities:
        md_lines.append(f"- **Opportunity:** {opp}")
    for lim in limitations:
        md_lines.append(f"- **Limitation:** {lim}")

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "dataset_name": dataset_name,
        "context_goal": context_goal,
        "detected_domains": domain_analysis["detected_domains"],
        "confidence_score": risk_assessment["confidence_score"],
        "confidence_basis": risk_assessment["confidence_basis"],
        "overall_risk_level": risk_assessment["overall_risk_level"],
        "priorities": alternatives_comparison["priorities"],
        "problem_identification": problem_identification,
        "opportunities": opportunities,
        "alternatives_comparison": alternatives_comparison,
        "historical_data_summary": historical_data_summary,
        "model_predictions_summary": model_predictions_summary,
        "recommendations": recommendations,
        "risk_flags": risk_assessment["risk_flags"],
        "limitations": limitations,
        "supporting_evidence": evidence_summary,
        "markdown_report": "\n".join(md_lines),
    }

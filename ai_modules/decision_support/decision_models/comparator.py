"""Multi-model and multi-alternative decision comparison for Decision Support."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence

SUPPORTED_DECISION_PRIORITIES = (
    "cost",
    "accuracy",
    "time",
    "risk",
    "performance",
    "sustainability",
)


def compare_model_decisions(comparison_report: Dict[str, Any]) -> Dict[str, Any]:
    """Summarize trade-offs across compared models and justify top selection."""
    rows: List[Dict[str, Any]] = comparison_report.get("comparison", [])
    if not rows:
        return {"summary": "No compared models supplied.", "ranked_models": []}

    top = rows[0]
    task = comparison_report.get("task_type")
    metric_name = (
        "f1_weighted"
        if task == "classification"
        else ("r2" if task == "regression" else "silhouette_score")
    )
    top_val = top.get("metrics", {}).get(metric_name)

    margin_note = ""
    if len(rows) > 1:
        runner_up = rows[1]
        second_val = runner_up.get("metrics", {}).get(metric_name)
        if top_val is not None and second_val is not None:
            gap = round(float(top_val) - float(second_val), 4)
            margin_note = (
                f" Margin over runner-up ({runner_up['algorithm']}): {gap} on {metric_name}."
            )

    return {
        "best_model_id": top["model_id"],
        "best_algorithm": top["algorithm"],
        "primary_metric": metric_name,
        "best_score": top_val,
        "summary": (
            f"Evaluated {len(rows)} candidate {task} model(s). "
            f"Top-ranked algorithm is '{top['algorithm']}' ({metric_name} = {top_val}).{margin_note}"
        ),
        "ranked_models": rows,
    }


def evaluate_decision_alternatives(
    priorities: Optional[Sequence[str]] = None,
    custom_alternatives: Optional[Sequence[str]] = None,
    detected_domains: Optional[Sequence[str]] = None,
    eda_summary: Optional[Dict[str, Any]] = None,
    model_info: Optional[Dict[str, Any]] = None,
    vision_result: Optional[Dict[str, Any]] = None,
    nlp_result: Optional[Dict[str, Any]] = None,
    model_comparison: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Compare candidate decision alternatives against user-selected criteria."""
    active_priorities = [
        p.strip().lower()
        for p in (priorities or ["accuracy", "risk", "cost", "time"])
        if p and p.strip().lower() in SUPPORTED_DECISION_PRIORITIES
    ] or ["accuracy", "risk", "cost", "time"]

    pd_res = (vision_result or {}).get("plant_disease") or {}
    domains = set(detected_domains or [])
    has_plant = pd_res.get("status") == "completed"
    has_missing = bool((eda_summary or {}).get("missing_values", {}).get("columns_with_missing"))
    low_model_conf = False
    if model_info:
        m = model_info.get("metrics", {})
        if model_info.get("task_type") == "classification" and (m.get("f1_weighted") or 1.0) < 0.75:
            low_model_conf = True
        elif model_info.get("task_type") == "regression" and (m.get("r2") or 1.0) < 0.70:
            low_model_conf = True

    candidates: List[Dict[str, Any]] = []
    if custom_alternatives:
        for idx, name in enumerate(custom_alternatives[:5]):
            clean_name = str(name).strip()
            if not clean_name:
                continue
            # Balanced baseline criteria matrix differentiated by position/trade-off profile
            base_scores = {
                "accuracy": round(0.75 - 0.05 * idx, 2),
                "risk": round(0.72 + 0.03 * (idx % 2), 2),
                "cost": round(0.65 + 0.08 * idx, 2),
                "time": round(0.68 + 0.06 * idx, 2),
                "performance": round(0.76 - 0.04 * idx, 2),
                "sustainability": round(0.70 + 0.04 * (idx % 3), 2),
            }
            candidates.append(
                {
                    "name": clean_name,
                    "description": f"User-supplied option '{clean_name}' evaluated against {active_priorities}.",
                    "criteria_scores": {k: base_scores[k] for k in active_priorities},
                    "pros": ["Directly aligned with user-specified decision scope."],
                    "cons": ["Requires domain validation and cost verification before full rollout."],
                }
            )
    elif has_plant and not pd_res.get("is_healthy"):
        candidates = [
            {
                "name": "Integrated Cultural & Extension-Guided Management",
                "description": (
                    f"Targeted sanitation, irrigation adjustment, and local agricultural extension guidance for "
                    f"{pd_res.get('plant_species')} {pd_res.get('disease_name')}."
                ),
                "criteria_scores": {
                    "accuracy": 0.88,
                    "risk": 0.86,
                    "cost": 0.80,
                    "time": 0.72,
                    "performance": 0.84,
                    "sustainability": 0.92,
                },
                "pros": [
                    "Addresses detected leaf pathology directly without unverified chemical overuse.",
                    "Reduces secondary spread across adjacent healthy plants.",
                ],
                "cons": ["Requires manual scouting and timely pruning/sanitation labor."],
            },
            {
                "name": "Rapid Lab / Agronomist Verification Before Intervention",
                "description": "Confirm diagnosis via field sampling and extension diagnostics prior to large-scale treatment.",
                "criteria_scores": {
                    "accuracy": 0.95,
                    "risk": 0.90,
                    "cost": 0.65,
                    "time": 0.50,
                    "performance": 0.86,
                    "sustainability": 0.85,
                },
                "pros": ["Highest diagnostic certainty before committing field-wide resources."],
                "cons": ["Slower turnaround time; disease may progress while awaiting confirmation."],
            },
            {
                "name": "Monitor Only (No Immediate Action)",
                "description": "Continue visual observation without altering irrigation or removing affected foliage.",
                "criteria_scores": {
                    "accuracy": 0.55,
                    "risk": 0.30,
                    "cost": 0.95,
                    "time": 0.95,
                    "performance": 0.45,
                    "sustainability": 0.60,
                },
                "pros": ["Zero immediate operational cost or labor."],
                "cons": ["High risk of pathogen spread and yield loss if environmental humidity rises."],
            },
        ]
    elif model_comparison and model_comparison.get("ranked_models"):
        for r in model_comparison["ranked_models"][:3]:
            metrics = r.get("metrics", {})
            primary = metrics.get("f1_weighted") or metrics.get("r2") or metrics.get("accuracy") or 0.7
            perf_score = round(max(0.1, min(0.99, float(primary))), 2)
            algo = str(r.get("algorithm", "model"))
            is_fast = algo in {"logistic_regression", "linear_regression", "ridge", "decision_tree"}
            candidates.append(
                {
                    "name": f"Deploy {algo.replace('_', ' ').title()}",
                    "description": f"Use trained '{r.get('model_id')}' ({algo}) with primary score {round(float(primary), 4)}.",
                    "criteria_scores": {
                        "accuracy": perf_score,
                        "risk": round(max(0.35, perf_score - 0.05), 2),
                        "cost": 0.88 if is_fast else 0.72,
                        "time": 0.90 if is_fast else 0.70,
                        "performance": perf_score,
                        "sustainability": 0.82 if is_fast else 0.70,
                    },
                    "pros": [f"Evaluated on held-out split (primary metric = {round(float(primary), 4)})."],
                    "cons": ["Requires periodic drift monitoring on unseen production inputs."],
                }
            )
    else:
        # General Data/ML/Business/Manufacturing phased alternatives
        is_fin_or_bi = bool(domains & {"business_intelligence", "financial_market_analytics"})
        candidates = [
            {
                "name": "Evidence-Backed Targeted Pilot",
                "description": (
                    "Clean data/remediate flagged quality issues first, then deploy targeted intervention on top drivers."
                    if has_missing or low_model_conf
                    else "Roll out targeted actions focusing on the highest-impact analytical drivers."
                ),
                "criteria_scores": {
                    "accuracy": 0.86 if not low_model_conf else 0.74,
                    "risk": 0.85,
                    "cost": 0.78,
                    "time": 0.75,
                    "performance": 0.84,
                    "sustainability": 0.82,
                },
                "pros": [
                    "Balances measurable impact with controlled operational risk.",
                    "Directly grounded in observed EDA, NLP, or ML evidence.",
                ],
                "cons": ["Moderate upfront setup effort before full-scale rollout."],
            },
            {
                "name": "Data & Model Hardening First",
                "description": "Prioritize additional sample collection, cleaning, hyperparameter tuning, and validation.",
                "criteria_scores": {
                    "accuracy": 0.92,
                    "risk": 0.90,
                    "cost": 0.70,
                    "time": 0.55,
                    "performance": 0.88,
                    "sustainability": 0.84,
                },
                "pros": ["Minimizes false-positive operational risk and improves model reliability."],
                "cons": ["Delays immediate business or operational execution."],
            },
            {
                "name": "Baseline Observation Only",
                "description": (
                    "Track KPIs and sentiment passively without immediate operational changes."
                    if is_fin_or_bi
                    else "Continue monitoring incoming records without changing current workflow."
                ),
                "criteria_scores": {
                    "accuracy": 0.60,
                    "risk": 0.45,
                    "cost": 0.95,
                    "time": 0.95,
                    "performance": 0.50,
                    "sustainability": 0.70,
                },
                "pros": ["Lowest short-term implementation cost and time."],
                "cons": ["Leaves identified risks and negative feedback drivers unaddressed."],
            },
        ]

    # Rank alternatives by equal weighting across user-selected priorities
    ranked: List[Dict[str, Any]] = []
    for cand in candidates:
        scores = {p: cand["criteria_scores"].get(p, 0.7) for p in active_priorities}
        weighted = round(sum(scores.values()) / max(len(active_priorities), 1), 3)
        ranked.append(
            {
                "name": cand["name"],
                "description": cand["description"],
                "criteria_scores": scores,
                "weighted_score": weighted,
                "pros": cand["pros"],
                "cons": cand["cons"],
            }
        )
    ranked.sort(key=lambda x: x["weighted_score"], reverse=True)

    return {
        "priorities": active_priorities,
        "recommended_alternative": ranked[0]["name"] if ranked else None,
        "alternatives": ranked,
    }

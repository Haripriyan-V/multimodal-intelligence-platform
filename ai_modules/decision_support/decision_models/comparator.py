"""Multi-model result comparison for Decision Support."""

from __future__ import annotations

from typing import Any, Dict, List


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

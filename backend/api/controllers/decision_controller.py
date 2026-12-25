"""Decision Support controller."""

from __future__ import annotations

from typing import Any, Dict

from backend.api.schemas.decision import DecisionSupportRequest
from backend.config.settings import Settings
from backend.services.decision_service import DecisionService


def generate_decision_report_controller(
    payload: DecisionSupportRequest,
    settings: Settings,
) -> Dict[str, Any]:
    service = DecisionService(settings)
    return service.generate_report(
        dataset_id=payload.dataset_id,
        model_id=payload.model_id,
        prediction_records=payload.prediction_records,
        context_goal=payload.context_goal,
        nlp_result=payload.nlp_result,
        vision_result=payload.vision_result,
        model_comparison=payload.model_comparison,
        priorities=payload.priorities,
        alternatives=payload.alternatives,
    )

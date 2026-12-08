"""Decision Support API routes."""

from fastapi import APIRouter, Depends

from backend.api.controllers.decision_controller import generate_decision_report_controller
from backend.api.schemas.decision import DecisionSupportRequest, DecisionSupportResponse
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/decision-support", tags=["Decision Support"])


@router.post("/generate", response_model=DecisionSupportResponse)
def generate_decision_report_endpoint(
    payload: DecisionSupportRequest,
    settings: Settings = Depends(get_settings),
):
    return generate_decision_report_controller(payload=payload, settings=settings)

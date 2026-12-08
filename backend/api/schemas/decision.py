"""Decision Support Pydantic schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DecisionSupportRequest(BaseModel):
    dataset_id: Optional[str] = None
    model_id: Optional[str] = None
    prediction_records: Optional[List[Dict[str, Any]]] = None
    context_goal: Optional[str] = None


class DecisionSupportResponse(BaseModel):
    generated_at: str
    dataset_name: Optional[str] = None
    context_goal: Optional[str] = None
    confidence_score: Optional[float] = None
    confidence_basis: str
    overall_risk_level: str
    recommendations: List[Dict[str, Any]]
    risk_flags: List[Dict[str, Any]]
    limitations: List[str]
    supporting_evidence: Dict[str, Any]
    markdown_report: str

"""Decision Support Pydantic schemas."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class DecisionSupportRequest(BaseModel):
    dataset_id: Optional[str] = None
    model_id: Optional[str] = None
    prediction_records: Optional[List[Dict[str, Any]]] = None
    context_goal: Optional[str] = None
    nlp_result: Optional[Dict[str, Any]] = None
    vision_result: Optional[Dict[str, Any]] = None
    model_comparison: Optional[Dict[str, Any]] = None
    priorities: Optional[List[str]] = None
    alternatives: Optional[List[str]] = None


class DecisionSupportResponse(BaseModel):
    generated_at: str
    dataset_name: Optional[str] = None
    context_goal: Optional[str] = None
    detected_domains: List[str] = Field(default_factory=list)
    confidence_score: Optional[float] = None
    confidence_basis: str
    overall_risk_level: str
    priorities: List[str] = Field(default_factory=list)
    problem_identification: List[str] = Field(default_factory=list)
    opportunities: List[str] = Field(default_factory=list)
    alternatives_comparison: Optional[Dict[str, Any]] = None
    recommendations: List[Dict[str, Any]]
    risk_flags: List[Dict[str, Any]]
    limitations: List[str]
    supporting_evidence: Dict[str, Any]
    markdown_report: str

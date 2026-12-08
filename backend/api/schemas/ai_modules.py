"""Pydantic schemas for extensible NLP, Vision, and Generative AI endpoints."""

from typing import Any, Dict, List
from pydantic import BaseModel, Field


class NlpAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1)
    top_k_keywords: int = Field(default=8, ge=1, le=30)


class NlpAnalyzeResponse(BaseModel):
    preprocessing: Dict[str, Any]
    sentiment: Dict[str, Any]


class PromptPreviewRequest(BaseModel):
    template_name: str
    variables: Dict[str, Any] = Field(default_factory=dict)
    provider: str = "openai"


class PromptPreviewResponse(BaseModel):
    rendered_prompt: Dict[str, str]
    provider_status: Dict[str, Any]

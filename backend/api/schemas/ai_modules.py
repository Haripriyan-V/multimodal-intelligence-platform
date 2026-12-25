"""Pydantic schemas for extensible NLP, Vision, and Generative AI endpoints."""

from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field


class NlpAnalyzeRequest(BaseModel):
    text: str = Field(..., min_length=1)
    top_k_keywords: int = Field(default=8, ge=1, le=30)
    use_transformer: bool = False


class NlpAnalyzeResponse(BaseModel):
    preprocessing: Dict[str, Any]
    sentiment: Dict[str, Any]


class NlpTaskRequest(BaseModel):
    text: str = Field(..., min_length=1)
    task: Literal[
        "preprocess", "sentiment", "ner", "summarize", "classify", "qa", "full"
    ] = "full"
    top_k_keywords: int = Field(default=8, ge=1, le=30)
    max_sentences: int = Field(default=3, ge=1, le=10)
    categories: Optional[List[str]] = None
    question: Optional[str] = None
    use_transformer: bool = True
    summarization_mode: Literal["extractive", "abstractive"] = "extractive"
    classification_mode: Literal["semantic", "transformer"] = "semantic"


class PromptPreviewRequest(BaseModel):
    template_name: str
    variables: Dict[str, Any] = Field(default_factory=dict)
    provider: str = "openai"


class PromptPreviewResponse(BaseModel):
    rendered_prompt: Dict[str, str]
    provider_status: Dict[str, Any]


class GenAiAssistantRequest(BaseModel):
    query: str = Field(..., min_length=1)
    mode: Literal[
        "auto",
        "general_ai",
        "data_science",
        "machine_learning",
        "nlp",
        "computer_vision",
        "document_rag",
        "cross_module",
        "decision_support",
    ] = "auto"
    provider: Literal[
        "auto", "openai", "huggingface", "gemini", "groq", "openrouter", "ollama"
    ] = "openai"
    enable_fallback: bool = False
    session_id: Optional[str] = None
    explanation_mode: Optional[str] = None
    selected_modules: Optional[List[str]] = None
    dataset_id: Optional[str] = None
    model_id: Optional[str] = None
    prediction_records: Optional[List[Dict[str, Any]]] = None
    text_input: Optional[str] = None
    compare_text: Optional[str] = None
    nlp_result: Optional[Dict[str, Any]] = None
    vision_result: Optional[Dict[str, Any]] = None
    decision_report: Optional[Dict[str, Any]] = None
    collection_id: str = "default"
    priorities: Optional[List[str]] = None
    alternatives: Optional[List[str]] = None


class RagQueryRequest(BaseModel):
    question: str = Field(..., min_length=1)
    collection_id: str = Field(default="default", min_length=1, max_length=64)
    top_k: int = Field(default=4, ge=1, le=10)
    min_score: float = Field(default=0.12, ge=0.0, le=0.95)
    provider: Literal[
        "auto", "openai", "huggingface", "gemini", "groq", "openrouter", "ollama"
    ] = "auto"
    enable_fallback: bool = True

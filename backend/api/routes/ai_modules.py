"""Extensible AI specialization routes (NLP, Computer Vision, Generative AI)."""

from fastapi import APIRouter, Depends, File, UploadFile

from backend.api.controllers.ai_modules_controller import (
    genai_prompt_preview_controller,
    get_ai_capabilities_controller,
    nlp_analyze_controller,
    vision_inspect_controller,
)
from backend.api.schemas.ai_modules import (
    NlpAnalyzeRequest,
    NlpAnalyzeResponse,
    PromptPreviewRequest,
    PromptPreviewResponse,
)
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/ai", tags=["AI Module Foundations"])


@router.get("/capabilities")
def get_capabilities(settings: Settings = Depends(get_settings)):
    return get_ai_capabilities_controller(settings=settings)


@router.post("/nlp/analyze", response_model=NlpAnalyzeResponse)
def analyze_text(
    payload: NlpAnalyzeRequest,
    settings: Settings = Depends(get_settings),
):
    return nlp_analyze_controller(payload=payload, settings=settings)


@router.post("/vision/inspect")
async def inspect_image(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
):
    return await vision_inspect_controller(file=file, settings=settings)


@router.post("/genai/prompt-preview", response_model=PromptPreviewResponse)
def preview_genai_prompt(
    payload: PromptPreviewRequest,
    settings: Settings = Depends(get_settings),
):
    return genai_prompt_preview_controller(payload=payload, settings=settings)

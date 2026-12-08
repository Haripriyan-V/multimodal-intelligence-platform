"""Controller for NLP, Computer Vision, and Generative AI routes."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import UploadFile

from backend.api.schemas.ai_modules import NlpAnalyzeRequest, PromptPreviewRequest
from backend.config.settings import Settings
from backend.services.ai_modules_service import AIModulesService


def get_ai_capabilities_controller(settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).get_capabilities()


def nlp_analyze_controller(payload: NlpAnalyzeRequest, settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).analyze_text(
        text=payload.text,
        top_k_keywords=payload.top_k_keywords,
    )


async def vision_inspect_controller(file: UploadFile, settings: Settings) -> Dict[str, Any]:
    return await AIModulesService(settings).inspect_and_classify_image(file=file)


def genai_prompt_preview_controller(
    payload: PromptPreviewRequest, settings: Settings
) -> Dict[str, Any]:
    return AIModulesService(settings).preview_prompt(
        template_name=payload.template_name,
        variables=payload.variables,
        provider=payload.provider,
    )

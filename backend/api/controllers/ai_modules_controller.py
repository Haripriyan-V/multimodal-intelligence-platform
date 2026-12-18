"""Controller for NLP, Computer Vision, and Generative AI routes."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from fastapi import UploadFile

from backend.api.schemas.ai_modules import (
    GenAiAssistantRequest,
    NlpAnalyzeRequest,
    NlpTaskRequest,
    PromptPreviewRequest,
    RagQueryRequest,
)
from backend.config.settings import Settings
from backend.services.ai_modules_service import AIModulesService


def get_ai_capabilities_controller(settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).get_capabilities()


def nlp_analyze_controller(payload: NlpAnalyzeRequest, settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).analyze_text(
        text=payload.text,
        top_k_keywords=payload.top_k_keywords,
        use_transformer=payload.use_transformer,
    )


def nlp_task_controller(payload: NlpTaskRequest, settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).run_nlp_task(
        text=payload.text,
        task=payload.task,
        top_k_keywords=payload.top_k_keywords,
        max_sentences=payload.max_sentences,
        categories=payload.categories,
        question=payload.question,
        use_transformer=payload.use_transformer,
        summarization_mode=payload.summarization_mode,
        classification_mode=payload.classification_mode,
    )


async def nlp_upload_controller(
    file: UploadFile,
    task: str,
    categories: Optional[str],
    question: Optional[str],
    max_sentences: int,
    use_transformer: bool,
    settings: Settings,
) -> Dict[str, Any]:
    cat_list: Optional[List[str]] = (
        [c.strip() for c in categories.split(",") if c.strip()] if categories else None
    )
    return await AIModulesService(settings).analyze_uploaded_text(
        file=file,
        task=task,
        max_sentences=max_sentences,
        categories=cat_list,
        question=question,
        use_transformer=use_transformer,
    )


async def vision_inspect_controller(file: UploadFile, settings: Settings) -> Dict[str, Any]:
    return await AIModulesService(settings).inspect_and_classify_image(file=file)


async def vision_image_task_controller(
    file: UploadFile,
    task: str,
    operation: str,
    confidence_threshold: float,
    top_k: int,
    settings: Settings,
) -> Dict[str, Any]:
    return await AIModulesService(settings).run_vision_image_task(
        file=file,
        task=task,
        operation=operation,
        confidence_threshold=confidence_threshold,
        top_k=top_k,
    )


async def vision_video_task_controller(
    file: UploadFile,
    max_frames: int,
    run_object_detection: bool,
    confidence_threshold: float,
    settings: Settings,
) -> Dict[str, Any]:
    return await AIModulesService(settings).run_vision_video_task(
        file=file,
        max_frames=max_frames,
        run_object_detection=run_object_detection,
        confidence_threshold=confidence_threshold,
    )


def genai_prompt_preview_controller(
    payload: PromptPreviewRequest, settings: Settings
) -> Dict[str, Any]:
    return AIModulesService(settings).preview_prompt(
        template_name=payload.template_name,
        variables=payload.variables,
        provider=payload.provider,
    )


def genai_assistant_controller(
    payload: GenAiAssistantRequest, settings: Settings
) -> Dict[str, Any]:
    return AIModulesService(settings).run_genai_assistant(
        query=payload.query,
        provider=payload.provider,
        enable_fallback=payload.enable_fallback,
        session_id=payload.session_id,
        explanation_mode=payload.explanation_mode,
        dataset_id=payload.dataset_id,
        model_id=payload.model_id,
        nlp_result=payload.nlp_result,
        vision_result=payload.vision_result,
        decision_report=payload.decision_report,
    )


def genai_clear_session_controller(session_id: str, settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).clear_genai_session(session_id=session_id)


async def rag_upload_controller(
    files: List[UploadFile], collection_id: str, settings: Settings
) -> Dict[str, Any]:
    return await AIModulesService(settings).index_rag_documents(
        files=files, collection_id=collection_id
    )


def rag_list_controller(collection_id: str, settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).list_rag_documents(collection_id=collection_id)


def rag_clear_controller(collection_id: str, settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).clear_rag_documents(collection_id=collection_id)


def rag_query_controller(payload: RagQueryRequest, settings: Settings) -> Dict[str, Any]:
    return AIModulesService(settings).query_rag_documents(
        question=payload.question,
        collection_id=payload.collection_id,
        top_k=payload.top_k,
        min_score=payload.min_score,
        provider=payload.provider,
        enable_fallback=payload.enable_fallback,
    )

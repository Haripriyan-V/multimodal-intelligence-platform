"""Controller for NLP, Computer Vision, and Generative AI routes."""

from __future__ import annotations

import json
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
        mode=payload.mode,
        provider=payload.provider,
        enable_fallback=payload.enable_fallback,
        session_id=payload.session_id,
        explanation_mode=payload.explanation_mode,
        selected_modules=payload.selected_modules,
        dataset_id=payload.dataset_id,
        model_id=payload.model_id,
        prediction_records=payload.prediction_records,
        text_input=payload.text_input,
        compare_text=payload.compare_text,
        nlp_result=payload.nlp_result,
        vision_result=payload.vision_result,
        decision_report=payload.decision_report,
        collection_id=payload.collection_id,
        priorities=payload.priorities,
        alternatives=payload.alternatives,
    )


async def genai_assistant_upload_controller(
    query: str,
    mode: str,
    provider: str,
    enable_fallback: bool,
    session_id: Optional[str],
    selected_modules: Optional[str],
    dataset_id: Optional[str],
    model_id: Optional[str],
    text_input: Optional[str],
    collection_id: str,
    priorities: Optional[str],
    image_file: Optional[UploadFile],
    nlp_result_json: Optional[str],
    vision_result_json: Optional[str],
    decision_report_json: Optional[str],
    settings: Settings,
) -> Dict[str, Any]:
    mods = [m.strip() for m in selected_modules.split(",") if m.strip()] if selected_modules else None
    prio_list = [p.strip() for p in priorities.split(",") if p.strip()] if priorities else None
    nlp_res = json.loads(nlp_result_json) if nlp_result_json and nlp_result_json.strip() else None
    vis_res = json.loads(vision_result_json) if vision_result_json and vision_result_json.strip() else None
    dec_res = json.loads(decision_report_json) if decision_report_json and decision_report_json.strip() else None

    return await AIModulesService(settings).run_genai_assistant_upload(
        query=query,
        mode=mode,
        provider=provider,
        enable_fallback=enable_fallback,
        session_id=session_id,
        selected_modules=mods,
        dataset_id=dataset_id or None,
        model_id=model_id or None,
        text_input=text_input or None,
        collection_id=collection_id or "default",
        priorities=prio_list,
        image_file=image_file,
        nlp_result=nlp_res,
        vision_result=vis_res,
        decision_report=dec_res,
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

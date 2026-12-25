"""Extensible AI specialization routes (NLP, Computer Vision, Generative AI)."""

from typing import List, Optional

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile

from backend.api.controllers.ai_modules_controller import (
    genai_assistant_controller,
    genai_assistant_upload_controller,
    genai_clear_session_controller,
    genai_prompt_preview_controller,
    get_ai_capabilities_controller,
    nlp_analyze_controller,
    nlp_task_controller,
    nlp_upload_controller,
    rag_clear_controller,
    rag_list_controller,
    rag_query_controller,
    rag_upload_controller,
    vision_image_task_controller,
    vision_inspect_controller,
    vision_video_task_controller,
)
from backend.api.schemas.ai_modules import (
    GenAiAssistantRequest,
    NlpAnalyzeRequest,
    NlpAnalyzeResponse,
    NlpTaskRequest,
    PromptPreviewRequest,
    PromptPreviewResponse,
    RagQueryRequest,
)
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/ai", tags=["AI Modules (NLP, Vision, GenAI)"])


@router.get("/capabilities")
def get_capabilities(settings: Settings = Depends(get_settings)):
    return get_ai_capabilities_controller(settings=settings)


@router.post("/nlp/analyze", response_model=NlpAnalyzeResponse)
def analyze_text(
    payload: NlpAnalyzeRequest,
    settings: Settings = Depends(get_settings),
):
    return nlp_analyze_controller(payload=payload, settings=settings)


@router.post("/nlp/run")
def run_nlp_task(
    payload: NlpTaskRequest,
    settings: Settings = Depends(get_settings),
):
    return nlp_task_controller(payload=payload, settings=settings)


@router.post("/nlp/upload-analyze")
async def upload_and_analyze_text(
    file: UploadFile = File(...),
    task: str = Form(default="full"),
    categories: Optional[str] = Form(default=None),
    question: Optional[str] = Form(default=None),
    max_sentences: int = Form(default=3),
    use_transformer: bool = Form(default=True),
    settings: Settings = Depends(get_settings),
):
    return await nlp_upload_controller(
        file=file,
        task=task,
        categories=categories,
        question=question,
        max_sentences=max_sentences,
        use_transformer=use_transformer,
        settings=settings,
    )


@router.post("/vision/inspect")
async def inspect_image(
    file: UploadFile = File(...),
    settings: Settings = Depends(get_settings),
):
    return await vision_inspect_controller(file=file, settings=settings)


@router.post("/vision/image")
async def run_vision_image(
    file: UploadFile = File(...),
    task: str = Form(default="full"),
    operation: str = Form(default="enhance_clahe"),
    confidence_threshold: float = Form(default=0.25),
    top_k: int = Form(default=5),
    settings: Settings = Depends(get_settings),
):
    return await vision_image_task_controller(
        file=file,
        task=task,
        operation=operation,
        confidence_threshold=confidence_threshold,
        top_k=top_k,
        settings=settings,
    )


@router.post("/vision/video")
async def run_vision_video(
    file: UploadFile = File(...),
    max_frames: int = Form(default=6),
    run_object_detection: bool = Form(default=True),
    confidence_threshold: float = Form(default=0.25),
    settings: Settings = Depends(get_settings),
):
    return await vision_video_task_controller(
        file=file,
        max_frames=max_frames,
        run_object_detection=run_object_detection,
        confidence_threshold=confidence_threshold,
        settings=settings,
    )


@router.post("/genai/prompt-preview", response_model=PromptPreviewResponse)
def preview_genai_prompt(
    payload: PromptPreviewRequest,
    settings: Settings = Depends(get_settings),
):
    return genai_prompt_preview_controller(payload=payload, settings=settings)


@router.post("/genai/assistant")
def run_genai_assistant(
    payload: GenAiAssistantRequest,
    settings: Settings = Depends(get_settings),
):
    return genai_assistant_controller(payload=payload, settings=settings)


@router.post("/genai/assistant/upload")
async def run_genai_assistant_upload(
    query: str = Form(...),
    mode: str = Form(default="auto"),
    provider: str = Form(default="auto"),
    enable_fallback: bool = Form(default=True),
    session_id: Optional[str] = Form(default=None),
    selected_modules: Optional[str] = Form(default=None),
    dataset_id: Optional[str] = Form(default=None),
    model_id: Optional[str] = Form(default=None),
    text_input: Optional[str] = Form(default=None),
    collection_id: str = Form(default="default"),
    priorities: Optional[str] = Form(default=None),
    image_file: Optional[UploadFile] = File(default=None),
    nlp_result_json: Optional[str] = Form(default=None),
    vision_result_json: Optional[str] = Form(default=None),
    decision_report_json: Optional[str] = Form(default=None),
    settings: Settings = Depends(get_settings),
):
    return await genai_assistant_upload_controller(
        query=query,
        mode=mode,
        provider=provider,
        enable_fallback=enable_fallback,
        session_id=session_id,
        selected_modules=selected_modules,
        dataset_id=dataset_id,
        model_id=model_id,
        text_input=text_input,
        collection_id=collection_id,
        priorities=priorities,
        image_file=image_file,
        nlp_result_json=nlp_result_json,
        vision_result_json=vision_result_json,
        decision_report_json=decision_report_json,
        settings=settings,
    )


@router.delete("/genai/assistant/{session_id}")
def clear_genai_assistant_session(
    session_id: str,
    settings: Settings = Depends(get_settings),
):
    return genai_clear_session_controller(session_id=session_id, settings=settings)


@router.post("/rag/documents")
async def upload_rag_documents(
    files: List[UploadFile] = File(...),
    collection_id: str = Form(default="default"),
    settings: Settings = Depends(get_settings),
):
    return await rag_upload_controller(
        files=files, collection_id=collection_id, settings=settings
    )


@router.get("/rag/documents")
def list_rag_documents(
    collection_id: str = Query(default="default"),
    settings: Settings = Depends(get_settings),
):
    return rag_list_controller(collection_id=collection_id, settings=settings)


@router.delete("/rag/documents")
def clear_rag_documents(
    collection_id: str = Query(default="default"),
    settings: Settings = Depends(get_settings),
):
    return rag_clear_controller(collection_id=collection_id, settings=settings)


@router.post("/rag/query")
def query_rag_documents(
    payload: RagQueryRequest,
    settings: Settings = Depends(get_settings),
):
    return rag_query_controller(payload=payload, settings=settings)

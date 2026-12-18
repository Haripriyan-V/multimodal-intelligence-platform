"""Unified multimodal orchestration API routes."""

from typing import Optional

from fastapi import APIRouter, Depends, File, Form, UploadFile

from backend.api.controllers.multimodal_controller import (
    execute_multimodal_controller,
    get_scenarios_controller,
)
from backend.config.settings import Settings, get_settings

router = APIRouter(prefix="/multimodal", tags=["Multimodal Orchestration"])


@router.get("/scenarios")
def list_multimodal_scenarios():
    return get_scenarios_controller()


@router.post("/analyze")
async def run_multimodal_analysis(
    scenario: str = Form(default="general"),
    context_goal: Optional[str] = Form(default=None),
    dataset_id: Optional[str] = Form(default=None),
    ml_task_type: Optional[str] = Form(default=None),
    ml_algorithm: Optional[str] = Form(default=None),
    ml_target_column: Optional[str] = Form(default=None),
    model_id: Optional[str] = Form(default=None),
    prediction_records_json: Optional[str] = Form(default=None),
    text_input: Optional[str] = Form(default=None),
    text_file: Optional[UploadFile] = File(default=None),
    image_file: Optional[UploadFile] = File(default=None),
    video_file: Optional[UploadFile] = File(default=None),
    run_cv_detection: bool = Form(default=True),
    run_cv_segmentation: bool = Form(default=False),
    genai_provider: str = Form(default="openai"),
    generate_ai_narrative: bool = Form(default=True),
    settings: Settings = Depends(get_settings),
):
    return await execute_multimodal_controller(
        scenario=scenario,
        context_goal=context_goal,
        dataset_id=dataset_id,
        ml_task_type=ml_task_type,
        ml_algorithm=ml_algorithm,
        ml_target_column=ml_target_column,
        model_id=model_id,
        prediction_records_json=prediction_records_json,
        text_input=text_input,
        text_file=text_file,
        image_file=image_file,
        video_file=video_file,
        run_cv_detection=run_cv_detection,
        run_cv_segmentation=run_cv_segmentation,
        genai_provider=genai_provider,
        generate_ai_narrative=generate_ai_narrative,
        settings=settings,
    )

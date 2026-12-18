"""Controller for unified multimodal workflow endpoints."""

from __future__ import annotations

from typing import Any, Dict, Optional

from fastapi import UploadFile

from backend.config.settings import Settings
from backend.services.multimodal_service import MultimodalService


def get_scenarios_controller() -> Dict[str, Any]:
    return MultimodalService.get_scenarios()


async def execute_multimodal_controller(
    scenario: str,
    context_goal: Optional[str],
    dataset_id: Optional[str],
    ml_task_type: Optional[str],
    ml_algorithm: Optional[str],
    ml_target_column: Optional[str],
    model_id: Optional[str],
    prediction_records_json: Optional[str],
    text_input: Optional[str],
    text_file: Optional[UploadFile],
    image_file: Optional[UploadFile],
    video_file: Optional[UploadFile],
    run_cv_detection: bool,
    run_cv_segmentation: bool,
    genai_provider: str,
    generate_ai_narrative: bool,
    settings: Settings,
) -> Dict[str, Any]:
    return await MultimodalService(settings).execute_workflow(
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
    )

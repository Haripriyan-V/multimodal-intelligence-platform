"""Multimodal orchestration service bridging FastAPI uploads to run_multimodal_pipeline."""

from __future__ import annotations

import json
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, UploadFile
import pandas as pd

from ai_modules.data_science.data_collection.loader import load_dataset
from ai_modules.multimodal_orchestrator import run_multimodal_pipeline
from ai_modules.nlp.preprocessing.document_loader import extract_text_from_upload
from backend.config.settings import Settings
from backend.database.metadata_store import get_metadata_store
from backend.services.ml_service import MLService
from backend.storage import resolve_dataset_local_path

SCENARIO_DEFINITIONS = [
    {
        "id": "business_intelligence",
        "name": "Business Intelligence & Customer Analytics",
        "description": "Combines sales/churn dataset EDA, predictive ML modeling, customer feedback NLP sentiment/NER, and product visual inspection.",
        "recommended_dataset": "sample:customer_churn_sample.csv",
        "recommended_target": "churn",
        "recommended_task": "classification",
        "sample_text": "Enterprise customers praised onboarding speed, while monthly subscribers reported billing confusion and delayed support tickets.",
    },
    {
        "id": "financial_analysis",
        "name": "Financial & Market Intelligence",
        "description": "Combines market/asset tabular EDA, trend & dispersion risk profiling, regression/classification modeling, and financial news sentiment/NER.",
        "recommended_dataset": "sample:housing_metrics_sample.csv",
        "recommended_target": "property_price",
        "recommended_task": "regression",
        "sample_text": "Global Equities Index gained 3.4% in New York on Monday as central bank guidance signaled stable rates and resilient Q4 earnings.",
    },
    {
        "id": "general",
        "name": "General Multimodal Synthesis",
        "description": "Flexible workflow executing any combination of uploaded tabular, textual, image, and video inputs.",
        "recommended_dataset": "",
        "recommended_target": "",
        "recommended_task": "classification",
        "sample_text": "",
    },
]


class MultimodalService:
    """Coordinate end-to-end multimodal execution across uploaded files and workspace assets."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()
        self.store = get_metadata_store(self.settings)
        self.ml_service = MLService(settings)

    @staticmethod
    def get_scenarios() -> Dict[str, Any]:
        return {"scenarios": SCENARIO_DEFINITIONS}

    async def execute_workflow(
        self,
        scenario: str = "general",
        context_goal: Optional[str] = None,
        dataset_id: Optional[str] = None,
        ml_task_type: Optional[str] = None,
        ml_algorithm: Optional[str] = None,
        ml_target_column: Optional[str] = None,
        model_id: Optional[str] = None,
        prediction_records_json: Optional[str] = None,
        text_input: Optional[str] = None,
        text_file: Optional[UploadFile] = None,
        image_file: Optional[UploadFile] = None,
        video_file: Optional[UploadFile] = None,
        run_cv_detection: bool = True,
        run_cv_segmentation: bool = False,
        genai_provider: str = "openai",
        generate_ai_narrative: bool = True,
    ) -> Dict[str, Any]:
        df: Optional[pd.DataFrame] = None
        dataset_name: Optional[str] = None
        if dataset_id and dataset_id.strip():
            path = resolve_dataset_local_path(self.settings, dataset_id.strip(), store=self.store)
            df = load_dataset(path)
            dataset_name = path.name

        existing_model_info: Optional[Dict[str, Any]] = None
        if model_id and model_id.strip():
            existing_model_info = self.ml_service.get_model_info(model_id.strip())

        prediction_records: Optional[List[Dict[str, Any]]] = None
        if prediction_records_json and prediction_records_json.strip():
            parsed = json.loads(prediction_records_json)
            if not isinstance(parsed, list):
                raise ValueError("prediction_records_json must be a JSON array of records.")
            prediction_records = parsed

        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024

        combined_text = (text_input or "").strip()
        if text_file is not None and text_file.filename:
            raw_txt = await text_file.read()
            if len(raw_txt) > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"Text file exceeds {self.settings.max_upload_size_mb} MB limit.",
                )
            if raw_txt:
                extracted, _ = extract_text_from_upload(text_file.filename, raw_txt)
                combined_text = f"{combined_text}\n{extracted}".strip() if combined_text else extracted

        image_bytes: Optional[bytes] = None
        if image_file is not None and image_file.filename:
            raw_img = await image_file.read()
            if len(raw_img) > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"Image file exceeds {self.settings.max_upload_size_mb} MB limit.",
                )
            image_bytes = raw_img or None

        video_bytes: Optional[bytes] = None
        video_name = "video.mp4"
        if video_file is not None and video_file.filename:
            raw_vid = await video_file.read()
            if len(raw_vid) > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"Video file exceeds {self.settings.max_upload_size_mb} MB limit.",
                )
            video_bytes = raw_vid or None
            video_name = video_file.filename

        if (
            df is None
            and existing_model_info is None
            and not combined_text
            and not image_bytes
            and not video_bytes
        ):
            raise ValueError(
                "Supply at least one input modality (dataset_id, model_id, text, text_file, image_file, or video_file)."
            )

        api_key, model_name = self.settings.resolve_llm_credentials(genai_provider)
        fallback_providers = (
            self.settings.resolve_fallback_providers(genai_provider)
            if genai_provider.strip().lower() == "auto"
            else None
        )

        result = run_multimodal_pipeline(
            scenario=scenario,
            context_goal=context_goal,
            df=df,
            dataset_name=dataset_name,
            ml_task_type=ml_task_type or None,
            ml_algorithm=ml_algorithm or None,
            ml_target_column=ml_target_column or None,
            existing_model_info=existing_model_info,
            prediction_records=prediction_records,
            models_dir=self.settings.models_dir,
            text_input=combined_text or None,
            use_transformer_nlp=True,
            image_bytes=image_bytes,
            run_cv_detection=run_cv_detection,
            run_cv_segmentation=run_cv_segmentation,
            video_bytes=video_bytes,
            video_filename=video_name,
            genai_provider=genai_provider,
            genai_api_key=api_key,
            genai_model_name=model_name,
            genai_fallback_providers=fallback_providers,
            generate_ai_narrative=generate_ai_narrative,
        )

        if result["results"].get("decision_support"):
            self.store.save_decision_report(result["results"]["decision_support"])

        return result

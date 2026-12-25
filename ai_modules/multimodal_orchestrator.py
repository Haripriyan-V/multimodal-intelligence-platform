"""Common multimodal orchestration layer coordinating DS, ML, NLP, CV, GenAI, and Decision Support."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import pandas as pd

from ai_modules.computer_vision import (
    analyze_video_frames,
    classify_image_pretrained,
    classify_plant_disease,
    detect_objects_yolo,
    segment_image_semantic,
)
from ai_modules.data_science.exploratory_data_analysis.eda import run_eda
from ai_modules.decision_support.reporting.report_builder import build_decision_report
from ai_modules.generative_ai.chatbots.assistant import run_grounded_assistant
from ai_modules.machine_learning.model_training.trainer import train_model
from ai_modules.machine_learning.prediction.predictor import predict_from_records
from ai_modules.nlp import (
    analyze_sentiment,
    classify_text,
    extract_named_entities,
    preprocess_text_pipeline,
    summarize_text,
)


def run_multimodal_pipeline(
    scenario: str = "general",
    context_goal: Optional[str] = None,
    # Tabular / ML inputs
    df: Optional[pd.DataFrame] = None,
    dataset_name: Optional[str] = None,
    ml_task_type: Optional[str] = None,
    ml_algorithm: Optional[str] = None,
    ml_target_column: Optional[str] = None,
    existing_model_info: Optional[Dict[str, Any]] = None,
    prediction_records: Optional[List[Dict[str, Any]]] = None,
    models_dir: Union[str, Path] = "models",
    # Text / NLP inputs
    text_input: Optional[str] = None,
    nlp_categories: Optional[List[str]] = None,
    use_transformer_nlp: bool = True,
    # Visual / CV inputs
    image_bytes: Optional[bytes] = None,
    run_cv_detection: bool = True,
    run_cv_segmentation: bool = False,
    video_bytes: Optional[bytes] = None,
    video_filename: str = "video.mp4",
    # Generative AI inputs
    genai_provider: str = "openai",
    genai_api_key: Optional[str] = None,
    genai_model_name: Optional[str] = None,
    genai_fallback_providers: Optional[List[tuple[str, str, Optional[str]]]] = None,
    generate_ai_narrative: bool = True,
) -> Dict[str, Any]:
    """Coordinate all available modalities into one verified multimodal analytical report."""
    executed_modalities: List[str] = []
    skipped_modalities: List[Dict[str, str]] = []
    module_errors: List[Dict[str, str]] = []

    eda_summary: Optional[Dict[str, Any]] = None
    model_info: Optional[Dict[str, Any]] = existing_model_info
    prediction_result: Optional[Dict[str, Any]] = None
    nlp_result: Optional[Dict[str, Any]] = None
    vision_result: Optional[Dict[str, Any]] = None

    # 1. Data Science (Tabular EDA)
    if df is not None and not df.empty:
        try:
            eda_summary = run_eda(df)
            executed_modalities.append("data_science")
        except Exception as exc:
            module_errors.append({"module": "data_science", "error": str(exc)})
            skipped_modalities.append({"module": "data_science", "reason": f"Failed: {exc}"})
    else:
        skipped_modalities.append(
            {"module": "data_science", "reason": "No tabular dataset supplied."}
        )

    # 2. Machine Learning (Training or Prediction)
    if df is not None and ml_task_type and (ml_target_column or ml_task_type == "clustering"):
        try:
            model_info = train_model(
                df=df,
                task_type=ml_task_type,
                algorithm=ml_algorithm,
                target_column=ml_target_column,
                models_dir=models_dir,
            )
            executed_modalities.append("machine_learning_training")
        except Exception as exc:
            module_errors.append({"module": "machine_learning_training", "error": str(exc)})
            skipped_modalities.append(
                {"module": "machine_learning_training", "reason": f"Failed: {exc}"}
            )

    if model_info and prediction_records:
        try:
            prediction_result = predict_from_records(
                model_id_or_path=model_info["model_id"],
                records=prediction_records,
                models_dir=models_dir,
            )
            executed_modalities.append("machine_learning_prediction")
        except Exception as exc:
            module_errors.append({"module": "machine_learning_prediction", "error": str(exc)})
    elif ml_task_type and ml_task_type != "clustering" and not ml_target_column:
        skipped_modalities.append(
            {
                "module": "machine_learning",
                "reason": "ml_target_column is required for supervised ML training.",
            }
        )
    elif not model_info:
        skipped_modalities.append(
            {
                "module": "machine_learning",
                "reason": "No trained model or training configuration supplied.",
            }
        )

    # 3. Natural Language Processing (NLP)
    if text_input and text_input.strip():
        try:
            default_cats = (
                ["Earnings & Revenue", "Market Risk", "Monetary Policy", "Corporate Strategy"]
                if scenario == "financial_analysis"
                else (
                    ["Customer Praise", "Product Quality Issue", "Delivery & Support", "Pricing"]
                    if scenario == "business_intelligence"
                    else None
                )
            )
            nlp_result = {
                "preprocessing": preprocess_text_pipeline(text_input),
                "sentiment": analyze_sentiment(text_input, use_transformer=use_transformer_nlp),
                "ner": extract_named_entities(text_input),
                "summarization": summarize_text(text_input, max_sentences=3, mode="extractive"),
                "classification": classify_text(
                    text_input, categories=nlp_categories or default_cats, mode="semantic"
                ),
            }
            executed_modalities.append("nlp")
        except Exception as exc:
            module_errors.append({"module": "nlp", "error": str(exc)})
            skipped_modalities.append({"module": "nlp", "reason": f"Failed: {exc}"})
    else:
        skipped_modalities.append({"module": "nlp", "reason": "No text input supplied."})

    # 4. Computer Vision (Image & Video)
    if image_bytes or video_bytes:
        vision_payload: Dict[str, Any] = {}
        if image_bytes:
            try:
                weights_dir = Path(models_dir) / "pretrained"
                try:
                    vision_payload["plant_disease"] = classify_plant_disease(
                        image_bytes, top_k=5, weights_dir=weights_dir
                    )
                except Exception as pd_exc:
                    vision_payload["plant_disease_error"] = str(pd_exc)
                vision_payload["classification"] = classify_image_pretrained(image_bytes, top_k=5)
                if run_cv_detection:
                    try:
                        vision_payload["object_detection"] = detect_objects_yolo(
                            image_bytes, weights_dir=weights_dir
                        )
                    except Exception as det_exc:
                        vision_payload["object_detection_error"] = str(det_exc)
                if run_cv_segmentation:
                    try:
                        vision_payload["segmentation"] = segment_image_semantic(image_bytes)
                    except Exception as seg_exc:
                        vision_payload["segmentation_error"] = str(seg_exc)
                executed_modalities.append("computer_vision_image")
            except Exception as exc:
                module_errors.append({"module": "computer_vision_image", "error": str(exc)})
                skipped_modalities.append(
                    {"module": "computer_vision_image", "reason": f"Failed: {exc}"}
                )

        if video_bytes:
            try:
                vision_payload["video_analysis"] = analyze_video_frames(
                    source=video_bytes,
                    filename=video_filename,
                    max_frames=4,
                    run_object_detection=run_cv_detection,
                    weights_dir=Path(models_dir) / "pretrained",
                )
                executed_modalities.append("computer_vision_video")
            except Exception as exc:
                module_errors.append({"module": "computer_vision_video", "error": str(exc)})
                skipped_modalities.append(
                    {"module": "computer_vision_video", "reason": f"Failed: {exc}"}
                )

        if vision_payload:
            vision_result = vision_payload
    else:
        skipped_modalities.append(
            {"module": "computer_vision", "reason": "No image or video input supplied."}
        )

    # 5. Decision Support Synthesis
    decision_report = build_decision_report(
        dataset_name=dataset_name,
        eda_summary=eda_summary,
        model_info=model_info,
        prediction_result=prediction_result,
        context_goal=context_goal or f"{scenario.replace('_', ' ').title()} Multimodal Analysis",
        nlp_result=nlp_result,
        vision_result=vision_result,
    )
    executed_modalities.append("decision_support")

    # 6. Generative AI Narrative Explanation (grounded, honest about API keys)
    genai_explanation: Optional[Dict[str, Any]] = None
    if generate_ai_narrative:
        prompt_goal = (
            context_goal
            or f"Synthesize the {scenario.replace('_', ' ')} findings across all executed modalities and highlight key risks and recommendations."
        )
        genai_explanation = run_grounded_assistant(
            user_query=prompt_goal,
            provider_name=genai_provider,
            api_key=genai_api_key,
            model_name=genai_model_name,
            explanation_mode=f"multimodal_{scenario}",
            eda_summary=eda_summary,
            ml_result=model_info,
            nlp_result=nlp_result,
            vision_result=vision_result,
            decision_report=decision_report,
            fallback_providers=genai_fallback_providers,
        )
        if genai_explanation.get("status") == "completed":
            executed_modalities.append("generative_ai")
        else:
            skipped_modalities.append(
                {
                    "module": "generative_ai_narrative",
                    "reason": genai_explanation.get(
                        "configuration_instructions", "LLM provider API key not configured."
                    ),
                }
            )
    else:
        skipped_modalities.append(
            {"module": "generative_ai_narrative", "reason": "Narrative generation disabled."}
        )

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "scenario": scenario,
        "context_goal": context_goal,
        "executed_modalities": executed_modalities,
        "skipped_modalities": skipped_modalities,
        "module_errors": module_errors,
        "results": {
            "data_science": eda_summary,
            "machine_learning": {
                "model_info": model_info,
                "predictions": prediction_result,
            }
            if model_info or prediction_result
            else None,
            "nlp": nlp_result,
            "computer_vision": vision_result,
            "decision_support": decision_report,
            "generative_ai": genai_explanation,
        },
    }

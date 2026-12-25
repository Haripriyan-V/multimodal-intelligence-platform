"""Service layer for NLP, Computer Vision, and Generative AI capabilities."""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import HTTPException, UploadFile

from ai_modules.computer_vision import (
    SUPPORTED_IMAGE_EXTENSIONS,
    analyze_video_frames,
    apply_image_processing,
    classify_image_extensible,
    classify_image_pretrained,
    classify_plant_disease,
    detect_objects_yolo,
    extract_image_features,
    get_supported_plant_classes,
    segment_image_semantic,
)
from ai_modules.computer_vision.image_processing.preprocessor import _open_image
from ai_modules.data_science.data_collection.loader import load_dataset
from ai_modules.data_science.exploratory_data_analysis.eda import run_eda
from ai_modules.generative_ai import (
    ASSISTANT_MODES,
    INTENT_CATEGORIES,
    RagDocumentIndex,
    build_dataset_query_context,
    get_conversation_store,
    get_llm_provider,
    list_prompt_templates,
    render_prompt,
    run_grounded_assistant,
)
from ai_modules.nlp import (
    analyze_sentiment,
    answer_question_from_text,
    classify_text,
    extract_named_entities,
    extract_text_from_upload,
    preprocess_text_pipeline,
    summarize_text,
)
from backend.config.settings import Settings
from backend.database.metadata_store import get_metadata_store
from backend.services.assistant_router_service import AssistantRouterService
from backend.services.ml_service import MLService
from backend.storage import resolve_dataset_local_path
from backend.utils.file_manager import sanitize_filename


logger = logging.getLogger(__name__)


class AIModulesService:
    """Coordinate NLP, Computer Vision, and Generative AI capabilities."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.store = get_metadata_store(self.settings)
        self.ml_service = MLService(settings)

    def _validate_image_upload(self, file: UploadFile, content: bytes) -> None:
        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded image exceeds {self.settings.max_upload_size_mb} MB limit.",
            )
        if not content:
            raise ValueError("Uploaded image file is empty.")
        if file.filename:
            ext = Path(file.filename).suffix.lower()
            if ext and ext not in SUPPORTED_IMAGE_EXTENSIONS:
                raise ValueError(
                    f"Unsupported image format '{ext}'. Supported formats: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}"
                )
        # Validate decodable image payload early
        _open_image(content)

    @staticmethod
    def analyze_text(
        text: str,
        top_k_keywords: int = 8,
        use_transformer: bool = False,
    ) -> Dict[str, Any]:
        preprocessing = preprocess_text_pipeline(text=text, top_k_keywords=top_k_keywords)
        sentiment = analyze_sentiment(text=text, use_transformer=use_transformer)
        return {"preprocessing": preprocessing, "sentiment": sentiment}

    @staticmethod
    def run_nlp_task(
        text: str,
        task: str = "full",
        top_k_keywords: int = 8,
        max_sentences: int = 3,
        categories: Optional[List[str]] = None,
        question: Optional[str] = None,
        use_transformer: bool = True,
        summarization_mode: str = "extractive",
        classification_mode: str = "semantic",
    ) -> Dict[str, Any]:
        result: Dict[str, Any] = {"task": task, "text_length": len(text)}

        if task in {"preprocess", "full"}:
            result["preprocessing"] = preprocess_text_pipeline(
                text=text, top_k_keywords=top_k_keywords
            )
        if task in {"sentiment", "full"}:
            result["sentiment"] = analyze_sentiment(
                text=text, use_transformer=use_transformer
            )
        if task in {"ner", "full"}:
            result["ner"] = extract_named_entities(text=text)
        if task in {"summarize", "full"}:
            result["summarization"] = summarize_text(
                text=text, max_sentences=max_sentences, mode=summarization_mode
            )
        if task in {"classify", "full"}:
            result["classification"] = classify_text(
                text=text, categories=categories, mode=classification_mode
            )
        if task == "qa" or (task == "full" and question and question.strip()):
            if not question or not question.strip():
                raise ValueError("A non-empty 'question' is required for Question Answering.")
            result["qa"] = answer_question_from_text(
                context=text, question=question, use_transformer=use_transformer
            )

        return result

    async def analyze_uploaded_text(
        self,
        file: UploadFile,
        task: str = "full",
        top_k_keywords: int = 8,
        max_sentences: int = 3,
        categories: Optional[List[str]] = None,
        question: Optional[str] = None,
        use_transformer: bool = True,
    ) -> Dict[str, Any]:
        content = await file.read()
        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024
        if len(content) > max_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded text file exceeds {self.settings.max_upload_size_mb} MB limit.",
            )
        text, ext = extract_text_from_upload(file.filename or "", content)
        res = self.run_nlp_task(
            text=text,
            task=task,
            top_k_keywords=top_k_keywords,
            max_sentences=max_sentences,
            categories=categories,
            question=question,
            use_transformer=use_transformer,
        )
        res["source_filename"] = file.filename
        res["file_extension"] = ext
        res["extracted_text_preview"] = text[:600]
        return res

    async def inspect_and_classify_image(self, file: UploadFile) -> Dict[str, Any]:
        content = await file.read()
        self._validate_image_upload(file, content)
        return classify_image_extensible(
            source=content,
            pretrained_weights_dir=self.settings.models_dir / "pretrained",
        )

    async def run_vision_image_task(
        self,
        file: UploadFile,
        task: str = "full",
        operation: str = "enhance_clahe",
        confidence_threshold: float = 0.25,
        top_k: int = 5,
    ) -> Dict[str, Any]:
        content = await file.read()
        self._validate_image_upload(file, content)

        valid_tasks = {"process", "classify", "plant_disease", "detect", "segment", "features", "full"}
        norm_task = task.strip().lower()
        if norm_task not in valid_tasks:
            raise ValueError(f"Unsupported vision task '{task}'. Supported: {sorted(valid_tasks)}")

        weights_dir = self.settings.models_dir / "pretrained"
        out: Dict[str, Any] = {
            "task": norm_task,
            "filename": file.filename,
            "task_errors": {},
        }

        if norm_task in {"process", "full"}:
            try:
                out["processing"] = apply_image_processing(source=content, operation=operation)
            except Exception as exc:
                logger.exception("Image processing task failed for %s: %s", file.filename, exc)
                out["task_errors"]["processing"] = str(exc)
                out["processing"] = {"status": "error", "error": str(exc)}

        if norm_task in {"plant_disease", "full"}:
            try:
                out["plant_disease"] = classify_plant_disease(
                    source=content,
                    top_k=top_k,
                    weights_dir=weights_dir,
                )
            except Exception as exc:
                logger.exception("Plant disease classification failed for %s: %s", file.filename, exc)
                out["task_errors"]["plant_disease"] = str(exc)
                out["plant_disease"] = {
                    "status": "error",
                    "is_plant_leaf": False,
                    "message": f"Plant disease analysis encountered an error: {exc}",
                    "predictions": [],
                    "recommendations": None,
                }

        if norm_task in {"classify", "full"}:
            try:
                out["classification"] = classify_image_pretrained(source=content, top_k=top_k)
            except Exception as exc:
                logger.exception("General image classification failed for %s: %s", file.filename, exc)
                out["task_errors"]["classification"] = str(exc)
                out["classification"] = {"status": "error", "error": str(exc), "predictions": []}

        if norm_task in {"detect", "full"}:
            try:
                out["object_detection"] = detect_objects_yolo(
                    source=content,
                    confidence_threshold=confidence_threshold,
                    weights_dir=weights_dir,
                )
            except Exception as exc:
                logger.exception("YOLO object detection failed for %s: %s", file.filename, exc)
                out["task_errors"]["object_detection"] = str(exc)
                out["object_detection"] = {
                    "status": "error",
                    "error": str(exc),
                    "detection_count": 0,
                    "detections": [],
                }

        if norm_task in {"segment", "full"}:
            try:
                out["segmentation"] = segment_image_semantic(source=content)
            except Exception as exc:
                logger.exception("Image segmentation failed for %s: %s", file.filename, exc)
                out["task_errors"]["segmentation"] = str(exc)
                out["segmentation"] = {
                    "status": "error",
                    "error": str(exc),
                    "regions": [],
                }

        if norm_task in {"features", "full"}:
            try:
                out["features"] = extract_image_features(source=content)
            except Exception as exc:
                logger.exception("Feature extraction failed for %s: %s", file.filename, exc)
                out["task_errors"]["features"] = str(exc)
                out["features"] = {"status": "error", "error": str(exc)}

        return out

    async def run_vision_video_task(
        self,
        file: UploadFile,
        max_frames: int = 6,
        run_object_detection: bool = True,
        confidence_threshold: float = 0.25,
    ) -> Dict[str, Any]:
        content = await file.read()
        max_video_bytes = max(self.settings.max_upload_size_mb, 0) * 1024 * 1024
        if len(content) > max_video_bytes:
            raise HTTPException(
                status_code=413,
                detail=f"Uploaded video exceeds {self.settings.max_upload_size_mb} MB limit.",
            )
        return analyze_video_frames(
            source=content,
            filename=file.filename or "video.mp4",
            max_frames=max_frames,
            run_object_detection=run_object_detection,
            confidence_threshold=confidence_threshold,
            weights_dir=self.settings.models_dir / "pretrained",
            max_bytes=max_video_bytes,
        )

    def run_genai_assistant(
        self,
        query: str,
        provider: str = "openai",
        enable_fallback: bool = False,
        session_id: Optional[str] = None,
        explanation_mode: Optional[str] = None,
        mode: str = "auto",
        selected_modules: Optional[List[str]] = None,
        dataset_id: Optional[str] = None,
        model_id: Optional[str] = None,
        prediction_records: Optional[List[Dict[str, Any]]] = None,
        text_input: Optional[str] = None,
        compare_text: Optional[str] = None,
        nlp_result: Optional[Dict[str, Any]] = None,
        vision_result: Optional[Dict[str, Any]] = None,
        decision_report: Optional[Dict[str, Any]] = None,
        image_bytes: Optional[bytes] = None,
        image_filename: Optional[str] = None,
        collection_id: str = "default",
        priorities: Optional[List[str]] = None,
        alternatives: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        router_service = AssistantRouterService(self.settings)
        return router_service.execute(
            query=query,
            mode=mode,
            provider=provider,
            enable_fallback=enable_fallback,
            session_id=session_id,
            explanation_mode=explanation_mode,
            selected_modules=selected_modules,
            dataset_id=dataset_id,
            model_id=model_id,
            prediction_records=prediction_records,
            text_input=text_input,
            compare_text=compare_text,
            nlp_result=nlp_result,
            vision_result=vision_result,
            decision_report=decision_report,
            image_bytes=image_bytes,
            image_filename=image_filename,
            collection_id=collection_id,
            priorities=priorities,
            alternatives=alternatives,
        )

    async def run_genai_assistant_upload(
        self,
        query: str,
        mode: str = "auto",
        provider: str = "auto",
        enable_fallback: bool = True,
        session_id: Optional[str] = None,
        selected_modules: Optional[List[str]] = None,
        dataset_id: Optional[str] = None,
        model_id: Optional[str] = None,
        text_input: Optional[str] = None,
        collection_id: str = "default",
        priorities: Optional[List[str]] = None,
        image_file: Optional[UploadFile] = None,
        nlp_result: Optional[Dict[str, Any]] = None,
        vision_result: Optional[Dict[str, Any]] = None,
        decision_report: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        image_bytes: Optional[bytes] = None
        image_filename: Optional[str] = None
        if image_file is not None and image_file.filename:
            raw_img = await image_file.read()
            self._validate_image_upload(image_file, raw_img)
            image_bytes = raw_img
            image_filename = image_file.filename

        return self.run_genai_assistant(
            query=query,
            mode=mode,
            provider=provider,
            enable_fallback=enable_fallback,
            session_id=session_id,
            selected_modules=selected_modules,
            dataset_id=dataset_id,
            model_id=model_id,
            text_input=text_input,
            nlp_result=nlp_result,
            vision_result=vision_result,
            decision_report=decision_report,
            image_bytes=image_bytes,
            image_filename=image_filename,
            collection_id=collection_id,
            priorities=priorities,
        )

    def _get_rag_index(self, collection_id: str = "default") -> RagDocumentIndex:
        safe_col = sanitize_filename(collection_id or "default")
        rag_dir = self.settings.datasets_dir / "rag_store" / safe_col
        return RagDocumentIndex(
            storage_dir=rag_dir,
            embedding_model_name=self.settings.embedding_model_name,
            allow_embedding_download=False,
        )

    async def index_rag_documents(
        self,
        files: List[UploadFile],
        collection_id: str = "default",
    ) -> Dict[str, Any]:
        if not files:
            raise ValueError("Please upload at least one document for RAG indexing.")
        max_bytes = self.settings.max_upload_size_mb * 1024 * 1024
        file_payloads: List[tuple[str, bytes]] = []
        for f in files:
            raw = await f.read()
            if len(raw) > max_bytes:
                raise HTTPException(
                    status_code=413,
                    detail=f"Document '{f.filename}' exceeds {self.settings.max_upload_size_mb} MB limit.",
                )
            file_payloads.append((f.filename or "document.txt", raw))

        index = self._get_rag_index(collection_id)
        res = index.add_uploaded_files(file_payloads)
        res["collection_id"] = sanitize_filename(collection_id or "default")
        return res

    def list_rag_documents(self, collection_id: str = "default") -> Dict[str, Any]:
        res = self._get_rag_index(collection_id).list_documents()
        res["collection_id"] = sanitize_filename(collection_id or "default")
        return res

    def clear_rag_documents(self, collection_id: str = "default") -> Dict[str, Any]:
        res = self._get_rag_index(collection_id).clear()
        res["collection_id"] = sanitize_filename(collection_id or "default")
        return res

    def query_rag_documents(
        self,
        question: str,
        collection_id: str = "default",
        top_k: int = 4,
        min_score: float = 0.12,
        provider: str = "auto",
        enable_fallback: bool = True,
    ) -> Dict[str, Any]:
        index = self._get_rag_index(collection_id)
        norm_p = provider.strip().lower()
        if norm_p == "auto":
            ordered = self.settings.resolve_fallback_providers("auto")
            primary_name, primary_key, primary_model = ordered[0]
            fallbacks = ordered[1:]
        else:
            primary_name = norm_p
            primary_key, primary_model = self.settings.resolve_llm_credentials(norm_p)
            fallbacks = self.settings.resolve_fallback_providers(norm_p) if enable_fallback else None

        res = index.query(
            question=question,
            top_k=top_k,
            min_score=min_score,
            provider_name=primary_name,
            api_key=primary_key,
            model_name=primary_model,
            fallback_providers=fallbacks,
        )
        res["collection_id"] = sanitize_filename(collection_id or "default")
        return res

    @staticmethod
    def clear_genai_session(session_id: str) -> Dict[str, Any]:
        get_conversation_store().clear(session_id)
        return {"cleared": True, "session_id": session_id}

    def get_capabilities(self) -> Dict[str, Any]:
        provider_statuses = []
        for pname in ("gemini", "groq", "openrouter", "ollama", "openai", "huggingface"):
            cred, mname = self.settings.resolve_llm_credentials(pname)
            provider_statuses.append(
                get_llm_provider(pname, api_key=cred, model_name=mname).status()
            )
        return {
            "nlp": {
                "local_features": [
                    "tokenization",
                    "stopword_removal",
                    "stemming",
                    "spacy_lemmatization",
                    "spacy_ner",
                    "keyword_and_keyphrase_extraction",
                    "extractive_summarization",
                    "semantic_text_classification",
                    "transformer_sentiment_and_qa",
                ],
                "supported_file_formats": [".txt", ".md", ".csv", ".docx", ".pdf"],
            },
            "computer_vision": {
                "local_features": [
                    "opencv_processing_and_enhancement",
                    "plantvillage_leaf_validation_and_disease_classification",
                    "mobilenet_v3_classification",
                    "yolov8_object_detection",
                    "deeplabv3_semantic_segmentation",
                    "cnn_feature_extraction",
                    "opencv_video_frame_analysis",
                ],
                "supported_image_formats": [".png", ".jpg", ".jpeg", ".bmp", ".webp"],
                "supported_video_formats": [".mp4", ".avi", ".mov", ".webm", ".mkv"],
                "supported_plant_disease_classes": len(get_supported_plant_classes()),
                "supported_plant_crops": sorted(
                    {c["plant_species"] for c in get_supported_plant_classes()}
                ),
            },
            "generative_ai": {
                "prompt_templates": list_prompt_templates(),
                "assistant_modes": list(ASSISTANT_MODES),
                "intent_categories": list(INTENT_CATEGORIES),
                "providers": provider_statuses,
            },
        }

    def preview_prompt(
        self,
        template_name: str,
        variables: Dict[str, Any],
        provider: str = "openai",
    ) -> Dict[str, Any]:
        rendered = render_prompt(template_name=template_name, **variables)
        api_key, model_name = self.settings.resolve_llm_credentials(provider)
        llm_provider = get_llm_provider(
            provider=provider,
            api_key=api_key,
            model_name=model_name,
        )
        return {
            "rendered_prompt": rendered,
            "provider_status": llm_provider.status(),
        }

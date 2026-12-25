"""Unified cross-module AI Assistant orchestration and intent routing service."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Dict, List, Optional

from ai_modules.computer_vision import (
    apply_image_processing,
    classify_image_pretrained,
    classify_plant_disease,
    detect_objects_yolo,
    segment_image_semantic,
)
from ai_modules.data_science.data_collection.loader import load_dataset
from ai_modules.data_science.exploratory_data_analysis.eda import run_eda
from ai_modules.decision_support import build_decision_report
from ai_modules.generative_ai import (
    RagDocumentIndex,
    build_dataset_query_context,
    classify_query_intent,
    extract_inline_text_payload,
    get_conversation_store,
    get_llm_provider,
    invoke_llm_with_fallback,
    run_grounded_assistant,
)
from ai_modules.nlp import (
    analyze_sentiment,
    answer_question_from_text,
    classify_text,
    compute_text_similarity,
    detect_language,
    extract_named_entities,
    preprocess_text_pipeline,
    summarize_text,
)
from backend.config.settings import Settings
from backend.database.metadata_store import get_metadata_store
from backend.services.ml_service import MLService
from backend.storage import resolve_dataset_local_path
from backend.utils.file_manager import sanitize_filename

logger = logging.getLogger(__name__)


def _extract_inline_prediction_record(query: str, feature_columns: List[str]) -> Optional[Dict[str, Any]]:
    """Parse key=value or JSON object from a prediction prompt if present."""
    json_match = re.search(r"\{[^{}]+\}", query)
    if json_match:
        try:
            parsed = json.loads(json_match.group(0))
            if isinstance(parsed, dict) and parsed:
                return parsed
        except Exception:
            pass

    kv_pairs = re.findall(r"([A-Za-z0-9_]+)\s*=\s*(['\"]?[^,;\n]+['\"]?)", query)
    if kv_pairs:
        record: Dict[str, Any] = {}
        col_map = {c.lower(): c for c in feature_columns}
        for raw_k, raw_v in kv_pairs:
            key = col_map.get(raw_k.lower(), raw_k)
            val = raw_v.strip().strip("'\"")
            try:
                val_num: Any = int(val) if val.isdigit() else float(val)
                record[key] = val_num
            except ValueError:
                record[key] = val
        if record:
            return record
    return None


class AssistantRouterService:
    """Coordinate intent detection, selective module execution, and LLM synthesis."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.store = get_metadata_store(self.settings)
        self.ml_service = MLService(settings)

    def _get_rag_index(self, collection_id: str = "default") -> RagDocumentIndex:
        safe_col = sanitize_filename(collection_id or "default")
        rag_dir = self.settings.datasets_dir / "rag_store" / safe_col
        return RagDocumentIndex(
            storage_dir=rag_dir,
            embedding_model_name=self.settings.embedding_model_name,
            allow_embedding_download=False,
        )

    def _make_llm_router_fn(self, provider: str, enable_fallback: bool):
        api_key, model_name = self.settings.resolve_llm_credentials(provider)
        fallbacks = (
            self.settings.resolve_fallback_providers(provider)
            if (enable_fallback or provider.strip().lower() == "auto")
            else None
        )

        # Only attempt LLM intent classification if at least one provider is configured
        candidates = []
        if provider.strip().lower() != "auto":
            candidates.append((provider, api_key, model_name))
        if fallbacks:
            candidates.extend(fallbacks)
        has_configured = any(
            get_llm_provider(p_n, api_key=p_k, model_name=p_m).is_configured()
            for p_n, p_k, p_m in candidates
        )
        if not has_configured:
            return None

        def _classify(prompt: str) -> str:
            res = invoke_llm_with_fallback(
                user_prompt=prompt,
                system_prompt="You are a strict JSON query-intent router.",
                provider_name=provider,
                api_key=api_key,
                model_name=model_name,
                fallback_providers=fallbacks,
                temperature=0.0,
                max_tokens=160,
            )
            return res.get("content", "") if res.get("ok") else ""

        return _classify

    def _gather_data_science(
        self, dataset_id: Optional[str], query: str, notices: List[str]
    ) -> tuple[Optional[Dict[str, Any]], Optional[Dict[str, Any]], Optional[str]]:
        if not dataset_id:
            notices.append("No active dataset was selected for Data Science analysis.")
            return None, None, None
        path = resolve_dataset_local_path(self.settings, dataset_id, store=self.store)
        df = load_dataset(path)
        dataset_context = build_dataset_query_context(df, path.name, query)
        eda_summary = self.store.get_eda_run(dataset_id)
        if eda_summary is None:
            eda_summary = run_eda(df)
            self.store.save_eda_run(dataset_id, eda_summary)
        return dataset_context, eda_summary, path.name

    def _gather_machine_learning(
        self,
        model_id: Optional[str],
        query: str,
        prediction_records: Optional[List[Dict[str, Any]]],
        notices: List[str],
    ) -> tuple[Optional[Dict[str, Any]], Optional[List[Dict[str, Any]]], Optional[Dict[str, Any]]]:
        saved = self.ml_service.list_models().get("models", [])
        ml_result: Optional[Dict[str, Any]] = None
        if model_id:
            ml_result = self.ml_service.get_model_info(model_id)
        elif saved:
            ml_result = saved[0]

        wants_compare = bool(re.search(r"\b(compare|comparison|versus|vs|better|best model|models)\b", query, re.I))
        ml_comparison = saved if (wants_compare or len(saved) > 1) else None

        ml_prediction: Optional[Dict[str, Any]] = None
        records_to_predict = prediction_records
        if not records_to_predict and ml_result and re.search(r"\b(predict|forecast|estimate|suitability)\b", query, re.I):
            parsed = _extract_inline_prediction_record(query, ml_result.get("feature_columns", []))
            if parsed:
                records_to_predict = [parsed]

        if records_to_predict and ml_result:
            try:
                ml_prediction = self.ml_service.predict(
                    model_id=ml_result["model_id"],
                    records=records_to_predict,
                )
            except Exception as exc:
                notices.append(f"ML prediction could not execute: {exc}")
        elif re.search(r"\b(predict|forecast)\b", query, re.I) and not records_to_predict:
            if ml_result:
                notices.append(
                    f"Model '{ml_result['model_id']}' is ready; supply feature values ({ml_result.get('feature_columns', [])[:6]}) to run a live prediction."
                )
            else:
                notices.append("No trained ML model is available yet for live prediction.")

        if not ml_result and not saved:
            notices.append("No trained ML models are currently saved in the workspace.")

        return ml_result, ml_comparison, ml_prediction

    def _execute_nlp(
        self,
        text_input: Optional[str],
        compare_text: Optional[str],
        query: str,
        existing_nlp_result: Optional[Dict[str, Any]],
        notices: List[str],
    ) -> Optional[Dict[str, Any]]:
        target_text = (text_input or "").strip() or extract_inline_text_payload(query)
        if not target_text:
            if existing_nlp_result:
                return existing_nlp_result
            notices.append("No text payload was supplied for live NLP execution.")
            return None

        out: Dict[str, Any] = {
            "source_text_preview": target_text[:300],
            "preprocessing": preprocess_text_pipeline(target_text, top_k_keywords=8),
            "language": detect_language(target_text),
            "sentiment": analyze_sentiment(target_text, use_transformer=True),
            "ner": extract_named_entities(target_text),
            "summarization": summarize_text(target_text, max_sentences=2, mode="extractive"),
            "classification": classify_text(target_text, mode="semantic"),
        }
        if compare_text and compare_text.strip():
            out["similarity"] = compute_text_similarity(target_text, compare_text.strip())
        if "?" in query and not re.search(r"\b(sentiment|entities|summarize|language)\b", query, re.I):
            try:
                out["qa"] = answer_question_from_text(target_text, query, use_transformer=True)
            except Exception:
                pass
        return out

    def _execute_vision(
        self,
        image_bytes: Optional[bytes],
        image_filename: Optional[str],
        existing_vision_result: Optional[Dict[str, Any]],
        notices: List[str],
    ) -> Optional[Dict[str, Any]]:
        if not image_bytes:
            if existing_vision_result:
                return existing_vision_result
            notices.append("No image was supplied for live Computer Vision inference.")
            return None

        weights_dir = self.settings.models_dir / "pretrained"
        vision_out: Dict[str, Any] = {"filename": image_filename or "uploaded_image.png", "task_errors": {}}

        try:
            vision_out["processing"] = apply_image_processing(source=image_bytes, operation="enhance_clahe")
        except Exception as exc:
            vision_out["task_errors"]["processing"] = str(exc)

        try:
            vision_out["plant_disease"] = classify_plant_disease(
                source=image_bytes, top_k=5, weights_dir=weights_dir
            )
        except Exception as exc:
            vision_out["task_errors"]["plant_disease"] = str(exc)

        try:
            vision_out["object_detection"] = detect_objects_yolo(
                source=image_bytes, confidence_threshold=0.25, weights_dir=weights_dir
            )
        except Exception as exc:
            vision_out["task_errors"]["object_detection"] = str(exc)

        try:
            vision_out["segmentation"] = segment_image_semantic(source=image_bytes)
        except Exception as exc:
            vision_out["task_errors"]["segmentation"] = str(exc)

        try:
            vision_out["classification"] = classify_image_pretrained(source=image_bytes, top_k=5)
        except Exception as exc:
            vision_out["task_errors"]["classification"] = str(exc)

        return vision_out

    def execute(
        self,
        query: str,
        mode: str = "auto",
        provider: str = "auto",
        enable_fallback: bool = True,
        session_id: Optional[str] = None,
        explanation_mode: Optional[str] = None,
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
        rag_index = self._get_rag_index(collection_id)
        rag_meta = rag_index.list_documents()
        has_rag_docs = (rag_meta.get("total_chunks") or 0) > 0
        saved_models = self.ml_service.list_models().get("models", [])

        llm_router_fn = (
            self._make_llm_router_fn(provider, enable_fallback)
            if (mode or "auto").strip().lower() == "auto"
            else None
        )

        routing = classify_query_intent(
            query=query,
            mode=mode,
            has_dataset=bool(dataset_id),
            has_model=bool(model_id) or len(saved_models) > 0,
            has_image=bool(image_bytes),
            has_rag_docs=has_rag_docs,
            has_nlp_result=bool(nlp_result),
            has_vision_result=bool(vision_result),
            has_decision_report=bool(decision_report),
            selected_modules=selected_modules,
            inline_text=text_input,
            llm_classifier_fn=llm_router_fn,
        )

        if routing.needs_clarification:
            sid = session_id or "clarify_session"
            return {
                "status": "clarification_required",
                "session_id": sid,
                "explanation_mode": routing.intent,
                "response": routing.clarification_prompt,
                "routing": {
                    "mode": routing.mode,
                    "intent": routing.intent,
                    "is_conceptual": routing.is_conceptual,
                    "requires_execution": False,
                    "executed_modules": [],
                    "reason": routing.reason,
                    "router_source": routing.router_source,
                },
                "module_outputs": {},
                "module_notices": [],
                "grounded_context": {},
                "history": get_conversation_store().get_history(sid),
            }

        # Preserve explicit legacy callers passing dataset_id with generic dataset phrasing
        targets = list(routing.target_modules)
        if (
            dataset_id
            and not routing.is_conceptual
            and "data_science" not in targets
            and routing.intent in {"dataset_analysis", "business_intelligence", "multimodal_analysis"}
        ):
            targets.append("data_science")

        module_outputs: Dict[str, Any] = {}
        module_notices: List[str] = []
        executed_modules: List[str] = []

        dataset_context: Optional[Dict[str, Any]] = None
        eda_summary: Optional[Dict[str, Any]] = None
        dataset_name: Optional[str] = None
        ml_result: Optional[Dict[str, Any]] = None
        ml_comparison: Optional[List[Dict[str, Any]]] = None
        ml_prediction: Optional[Dict[str, Any]] = None
        active_nlp: Optional[Dict[str, Any]] = None
        active_vision: Optional[Dict[str, Any]] = None
        rag_result: Optional[Dict[str, Any]] = None
        active_decision: Optional[Dict[str, Any]] = None

        if "data_science" in targets:
            dataset_context, eda_summary, dataset_name = self._gather_data_science(
                dataset_id, query, module_notices
            )
            if eda_summary is not None:
                executed_modules.append("data_science")
                module_outputs["data_science"] = {
                    "dataset_name": dataset_name,
                    "overview": eda_summary.get("overview"),
                    "missing_values": eda_summary.get("missing_values"),
                    "analytical_summary": eda_summary.get("analytical_summary"),
                    "strong_correlations": eda_summary.get("correlations", {}).get("strong_correlations", [])[:5],
                }

        if "machine_learning" in targets:
            ml_result, ml_comparison, ml_prediction = self._gather_machine_learning(
                model_id, query, prediction_records, module_notices
            )
            if ml_result or ml_comparison or ml_prediction:
                executed_modules.append("machine_learning")
                module_outputs["machine_learning"] = {
                    "active_model": ml_result,
                    "compared_models": ml_comparison,
                    "prediction": ml_prediction,
                }

        if "nlp" in targets:
            active_nlp = self._execute_nlp(text_input, compare_text, query, nlp_result, module_notices)
            if active_nlp is not None:
                executed_modules.append("nlp")
                module_outputs["nlp"] = active_nlp

        if "computer_vision" in targets:
            active_vision = self._execute_vision(image_bytes, image_filename, vision_result, module_notices)
            if active_vision is not None:
                executed_modules.append("computer_vision")
                module_outputs["computer_vision"] = active_vision

        if "rag" in targets:
            if not has_rag_docs:
                module_notices.append(
                    "No documents are indexed in the RAG knowledge base yet. Upload PDF/DOCX/TXT/MD files to enable document-grounded Q&A."
                )
            else:
                norm_p = provider.strip().lower()
                if norm_p == "auto":
                    ordered = self.settings.resolve_fallback_providers("auto")
                    p_name, p_key, p_model = ordered[0]
                    fb = ordered[1:]
                else:
                    p_name = norm_p
                    p_key, p_model = self.settings.resolve_llm_credentials(norm_p)
                    fb = self.settings.resolve_fallback_providers(norm_p) if enable_fallback else None
                rag_result = rag_index.query(
                    question=query,
                    top_k=4,
                    min_score=0.08,
                    provider_name=p_name,
                    api_key=p_key,
                    model_name=p_model,
                    fallback_providers=fb,
                )
                executed_modules.append("rag")
                module_outputs["rag"] = rag_result

        if "decision_support" in targets:
            if any((eda_summary, ml_result, active_nlp, active_vision)):
                active_decision = build_decision_report(
                    dataset_name=dataset_name or dataset_id,
                    eda_summary=eda_summary,
                    model_info=ml_result,
                    prediction_result=ml_prediction,
                    context_goal=query,
                    nlp_result=active_nlp,
                    vision_result=active_vision,
                    priorities=priorities,
                    alternatives=alternatives,
                )
                self.store.save_decision_report(active_decision)
                executed_modules.append("decision_support")
                module_outputs["decision_support"] = active_decision
            elif decision_report:
                active_decision = decision_report
                executed_modules.append("decision_support")
                module_outputs["decision_support"] = active_decision
            else:
                module_notices.append(
                    "Decision Support requires at least one evidence source (dataset, ML model, NLP output, or Computer Vision output) before generating evidence-backed recommendations."
                )

        # If Document RAG already generated a complete cited answer, reuse it cleanly
        if (
            routing.intent == "document_rag"
            and rag_result is not None
            and executed_modules == ["rag"]
        ):
            sid = session_id or f"session_{sanitize_filename(collection_id)}"
            store = get_conversation_store()
            reply = rag_result.get("answer")
            if rag_result.get("status") == "completed" and reply:
                store.append_turn(sid, "user", query.strip())
                store.append_turn(sid, "assistant", reply)
            return {
                "status": rag_result.get("status", "completed"),
                "session_id": sid,
                "explanation_mode": "document_rag",
                "provider_status": rag_result.get("provider_status"),
                "provider_attempts": rag_result.get("provider_attempts", []),
                "fallback_used": False,
                "response": reply,
                "configuration_instructions": rag_result.get("configuration_instructions"),
                "grounded_context": {"document_rag": rag_result},
                "routing": {
                    "mode": routing.mode,
                    "intent": routing.intent,
                    "is_conceptual": False,
                    "requires_execution": True,
                    "executed_modules": executed_modules,
                    "reason": routing.reason,
                    "router_source": routing.router_source,
                },
                "module_outputs": module_outputs,
                "module_notices": module_notices,
                "history": store.get_history(sid),
            }

        api_key, model_name = self.settings.resolve_llm_credentials(provider)
        fallbacks = (
            self.settings.resolve_fallback_providers(provider)
            if (enable_fallback or provider.strip().lower() == "auto")
            else None
        )

        effective_mode = explanation_mode or routing.intent
        assistant_res = run_grounded_assistant(
            user_query=query,
            provider_name=provider,
            api_key=api_key,
            model_name=model_name,
            session_id=session_id,
            explanation_mode=effective_mode,
            dataset_context=dataset_context,
            eda_summary=eda_summary,
            ml_result=ml_result,
            ml_comparison=ml_comparison,
            ml_prediction=ml_prediction,
            nlp_result=active_nlp,
            vision_result=active_vision,
            rag_result=rag_result,
            decision_report=active_decision,
            fallback_providers=fallbacks,
        )

        assistant_res["routing"] = {
            "mode": routing.mode,
            "intent": routing.intent,
            "is_conceptual": routing.is_conceptual,
            "requires_execution": routing.requires_execution,
            "executed_modules": executed_modules,
            "reason": routing.reason,
            "router_source": routing.router_source,
        }
        assistant_res["module_outputs"] = module_outputs
        assistant_res["module_notices"] = module_notices
        return assistant_res

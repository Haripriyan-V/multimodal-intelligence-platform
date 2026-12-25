"""Generative AI assistant supporting Independent General AI and Cross-Module Grounded Intelligence."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import re
from typing import Any, Dict, List, Optional, Sequence, Tuple
import uuid

import httpx
import pandas as pd

from ai_modules.generative_ai.llm.provider import (
    BaseLLMProvider,
    ProviderConfigurationError,
    get_llm_provider,
)
from ai_modules.generative_ai.prompt_engineering.templates import render_prompt


class ConversationMemoryStore:
    """In-memory multi-turn conversation history store keyed by session_id."""

    def __init__(self, max_turns: int = 12):
        self.max_turns = max_turns
        self._sessions: Dict[str, List[Dict[str, str]]] = {}

    def get_history(self, session_id: str) -> List[Dict[str, str]]:
        return list(self._sessions.get(session_id, []))

    def append_turn(self, session_id: str, role: str, content: str) -> None:
        turns = self._sessions.setdefault(session_id, [])
        turns.append(
            {
                "role": role,
                "content": content,
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        )
        if len(turns) > self.max_turns * 2:
            self._sessions[session_id] = turns[-(self.max_turns * 2) :]

    def clear(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)


_CONVERSATION_STORE = ConversationMemoryStore()


def get_conversation_store() -> ConversationMemoryStore:
    return _CONVERSATION_STORE


def build_dataset_query_context(df: pd.DataFrame, dataset_name: str, question: str) -> Dict[str, Any]:
    """Extract factual pandas profile relevant to a natural-language dataset question."""
    q_lower = question.lower()
    matched_cols = [str(col) for col in df.columns if str(col).lower() in q_lower]
    numeric_cols = df.select_dtypes(include="number").columns.tolist()

    col_stats: Dict[str, Any] = {}
    inspect_cols = matched_cols or [str(c) for c in df.columns[:8]]
    for col in inspect_cols[:10]:
        series = df[col]
        if col in numeric_cols:
            clean = series.dropna()
            col_stats[col] = {
                "dtype": str(series.dtype),
                "missing": int(series.isna().sum()),
                "mean": round(float(clean.mean()), 4) if not clean.empty else None,
                "min": round(float(clean.min()), 4) if not clean.empty else None,
                "max": round(float(clean.max()), 4) if not clean.empty else None,
            }
        else:
            top = series.dropna().astype(str).value_counts().head(3)
            col_stats[col] = {
                "dtype": str(series.dtype),
                "missing": int(series.isna().sum()),
                "unique": int(series.nunique(dropna=True)),
                "top_values": {str(k): int(v) for k, v in top.items()},
            }

    return {
        "dataset_name": dataset_name,
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "matched_columns": matched_cols,
        "column_profiles": col_stats,
    }


def _clean_markdown_response(text: str) -> str:
    """Fix common malformed LLM Markdown quirks while preserving valid Markdown formatting."""
    if not text:
        return ""
    cleaned = text.replace("\r\n", "\n").strip()
    # Ensure a space after heading markers (e.g., "###Overview" -> "### Overview")
    cleaned = re.sub(r"(?m)^(\s{0,3}#{1,6})([^\s#])", r"\1 \2", cleaned)
    # Remove leading or trailing standalone horizontal rule dividers
    cleaned = re.sub(r"^\s*([-*_]){3,}\s*\n+", "", cleaned)
    cleaned = re.sub(r"\n+\s*([-*_]){3,}\s*$", "", cleaned)
    # Collapse excessive blank lines
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    # Close an unclosed fenced code block cleanly if truncated
    if cleaned.count("```") % 2 == 1:
        cleaned += "\n```"
    return cleaned.strip()


def _compact_json(data: Any, max_chars: int = 3800) -> str:
    txt = json.dumps(data, indent=2, default=str)
    return txt[:max_chars] + ("\n... [truncated]" if len(txt) > max_chars else "")


def _format_vision_bundle(vision_result: Dict[str, Any]) -> Dict[str, Any]:
    pd_res = vision_result.get("plant_disease") or {}
    det_res = vision_result.get("object_detection") or {}
    seg_res = vision_result.get("segmentation") or {}
    cls_res = vision_result.get("classification") or {}
    proc_res = vision_result.get("processing") or {}
    vid_res = vision_result.get("video_analysis") or {}

    out: Dict[str, Any] = {}
    if pd_res:
        pd_rec = pd_res.get("recommendations") or {}
        out["plant_disease"] = {
            "status": pd_res.get("status"),
            "is_plant_leaf": pd_res.get("is_plant_leaf"),
            "plant_species": pd_res.get("plant_species"),
            "disease_name": pd_res.get("disease_name"),
            "is_healthy": pd_res.get("is_healthy"),
            "confidence": pd_res.get("confidence"),
            "message": pd_res.get("message"),
            "symptoms": (pd_rec.get("symptoms") or [])[:4],
            "treatment_guidance": (pd_rec.get("treatment_guidance") or [])[:3],
            "prevention_methods": (pd_rec.get("prevention_methods") or [])[:3],
        }
    if det_res:
        out["object_detection"] = {
            "status": det_res.get("status"),
            "detection_count": det_res.get("detection_count"),
            "class_counts": det_res.get("class_counts"),
            "detections": (det_res.get("detections") or [])[:8],
            "message": det_res.get("message"),
        }
    elif vision_result.get("class_counts") or vision_result.get("aggregate_object_counts"):
        out["detection_counts"] = (
            vision_result.get("class_counts") or vision_result.get("aggregate_object_counts")
        )
    if seg_res:
        out["segmentation"] = {
            "status": seg_res.get("status"),
            "summary": seg_res.get("summary"),
            "top_regions": (seg_res.get("regions") or [])[:5],
        }
    elif vision_result.get("summary"):
        out["segmentation_summary"] = vision_result.get("summary")
    if cls_res and not (pd_res and pd_res.get("is_plant_leaf")):
        out["general_classification"] = (cls_res.get("predictions") or [])[:5]
    elif vision_result.get("predictions"):
        out["general_classification"] = (vision_result.get("predictions") or [])[:5]
    if proc_res:
        out["image_processing"] = {
            "operation": proc_res.get("operation"),
            "metadata": proc_res.get("metadata"),
        }
    if vid_res:
        out["video_analysis"] = {
            "video_metadata": vid_res.get("video_metadata"),
            "aggregate_object_counts": vid_res.get("aggregate_object_counts"),
            "summary": vid_res.get("summary"),
        }
    return out


def invoke_llm_with_fallback(
    user_prompt: str,
    system_prompt: str,
    provider_name: str = "openai",
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
    fallback_providers: Optional[Sequence[Tuple[str, Optional[str], Optional[str]]]] = None,
    temperature: float = 0.25,
    max_tokens: int = 800,
) -> Dict[str, Any]:
    """Execute an LLM call across primary and eligible fallback providers."""
    candidates: List[Tuple[str, Optional[str], Optional[str]]] = []
    if provider_name.strip().lower() != "auto":
        candidates.append((provider_name, api_key, model_name))
    if fallback_providers:
        for fb_name, fb_key, fb_model in fallback_providers:
            if not candidates or fb_name != candidates[0][0]:
                candidates.append((fb_name, fb_key, fb_model))
    if not candidates:
        candidates.append(("openai", api_key, model_name))

    attempts: List[Dict[str, str]] = []
    last_provider_status: Dict[str, Any] = {}
    last_error_status: Optional[str] = None
    last_error_msg = ""

    for p_name, p_key, p_model in candidates:
        provider: BaseLLMProvider = get_llm_provider(
            provider=p_name,
            api_key=p_key,
            model_name=p_model,
        )
        p_status = provider.status()
        last_provider_status = p_status

        if not provider.is_configured():
            attempts.append({"provider": p_name, "status": "api_key_required"})
            if last_error_status is None:
                last_error_status = "api_key_required"
                last_error_msg = (
                    f"Live LLM generation requires setting {p_status['required_env_var']} in your project .env file "
                    "and restarting the FastAPI backend. No fabricated AI response was generated."
                )
            continue

        try:
            llm_out = provider.generate(
                prompt=user_prompt,
                system_prompt=system_prompt,
                temperature=temperature,
                max_tokens=max_tokens,
            )
            attempts.append({"provider": p_name, "status": "completed"})
            return {
                "ok": True,
                "content": llm_out["content"].strip(),
                "usage": llm_out.get("usage", {}),
                "provider_status": p_status,
                "provider_attempts": attempts,
                "fallback_used": len(attempts) > 1,
            }
        except ProviderConfigurationError as exc:
            attempts.append({"provider": p_name, "status": "api_key_required", "detail": str(exc)})
            last_error_status = "api_key_required"
            last_error_msg = str(exc)
        except httpx.HTTPStatusError as exc:
            status_code = exc.response.status_code
            detail_msg = ""
            try:
                err_json = exc.response.json().get("error")
                if isinstance(err_json, dict):
                    detail_msg = err_json.get("message") or ""
                elif isinstance(err_json, str):
                    detail_msg = err_json
            except Exception:
                detail_msg = ""
            if status_code in (402, 429):
                readable = (
                    f"The {p_status['provider']} API key is configured, but the provider returned HTTP {status_code} "
                    "(quota/billing credits exhausted or rate limit reached). "
                    + (f"Provider details: {detail_msg}" if detail_msg else "Check your account billing/credits.")
                )
            elif status_code in (401, 403):
                readable = (
                    f"Authentication failed for {p_status['provider']} (HTTP {status_code}). "
                    "Verify or rotate the API key in .env."
                )
            else:
                readable = f"{p_status['provider']} API returned HTTP {status_code}. {detail_msg}".strip()
            attempts.append({"provider": p_name, "status": "provider_error", "detail": readable})
            last_error_status = "provider_error"
            last_error_msg = readable
        except httpx.HTTPError as exc:
            readable = f"Network error contacting {p_status['provider']}: {exc}"
            attempts.append({"provider": p_name, "status": "provider_error", "detail": readable})
            last_error_status = "provider_error"
            last_error_msg = readable

    return {
        "ok": False,
        "status": last_error_status or "api_key_required",
        "provider_status": last_provider_status,
        "provider_attempts": attempts,
        "configuration_instructions": last_error_msg,
    }


def run_grounded_assistant(
    user_query: str,
    provider_name: str = "openai",
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
    session_id: Optional[str] = None,
    explanation_mode: str = "assistant",
    dataset_context: Optional[Dict[str, Any]] = None,
    eda_summary: Optional[Dict[str, Any]] = None,
    ml_result: Optional[Dict[str, Any]] = None,
    ml_comparison: Optional[List[Dict[str, Any]]] = None,
    ml_prediction: Optional[Dict[str, Any]] = None,
    nlp_result: Optional[Dict[str, Any]] = None,
    vision_result: Optional[Dict[str, Any]] = None,
    rag_result: Optional[Dict[str, Any]] = None,
    decision_report: Optional[Dict[str, Any]] = None,
    fallback_providers: Optional[Sequence[Tuple[str, Optional[str], Optional[str]]]] = None,
) -> Dict[str, Any]:
    """Execute either Independent General AI or Grounded Cross-Module Assistant workflow."""
    if not isinstance(user_query, str) or not user_query.strip():
        raise ValueError("user_query must be a non-empty string.")

    sid = session_id or f"session_{uuid.uuid4().hex[:8]}"
    store = get_conversation_store()
    history = store.get_history(sid)

    grounded_bundle: Dict[str, Any] = {}
    if dataset_context:
        grounded_bundle["dataset_context"] = dataset_context
    if eda_summary:
        grounded_bundle["eda"] = {
            "overview": eda_summary.get("overview"),
            "missing_values": eda_summary.get("missing_values"),
            "analytical_summary": eda_summary.get("analytical_summary"),
            "strong_correlations": eda_summary.get("correlations", {}).get("strong_correlations", [])[:5],
            "outliers": {
                k: v for k, v in (eda_summary.get("outliers") or {}).items()
                if isinstance(v, dict) and v.get("outlier_count", 0) > 0
            },
        }
    if ml_result:
        grounded_bundle["machine_learning"] = {
            "model_id": ml_result.get("model_id"),
            "task_type": ml_result.get("task_type"),
            "algorithm": ml_result.get("algorithm"),
            "target_column": ml_result.get("target_column"),
            "metrics": ml_result.get("metrics"),
            "feature_importances": ml_result.get("feature_importances", [])[:6],
        }
    if ml_comparison:
        grounded_bundle["machine_learning_models_comparison"] = [
            {
                "model_id": m.get("model_id"),
                "task_type": m.get("task_type"),
                "algorithm": m.get("algorithm"),
                "target_column": m.get("target_column"),
                "metrics": m.get("metrics"),
            }
            for m in ml_comparison[:8]
        ]
    if ml_prediction:
        grounded_bundle["machine_learning_prediction"] = ml_prediction
    if nlp_result:
        grounded_bundle["nlp"] = {
            k: v
            for k, v in {
                "preprocessing": nlp_result.get("preprocessing"),
                "sentiment": nlp_result.get("sentiment"),
                "ner": nlp_result.get("ner"),
                "summarization": nlp_result.get("summarization"),
                "classification": nlp_result.get("classification"),
                "language": nlp_result.get("language"),
                "similarity": nlp_result.get("similarity"),
                "qa": nlp_result.get("qa"),
            }.items()
            if v is not None
        }
    if vision_result:
        grounded_bundle["computer_vision"] = _format_vision_bundle(vision_result)
    if rag_result and rag_result.get("sources"):
        grounded_bundle["document_rag"] = {
            "status": rag_result.get("status"),
            "sources": rag_result.get("sources", [])[:4],
        }
    if decision_report:
        grounded_bundle["decision_support"] = {
            "overall_risk_level": decision_report.get("overall_risk_level"),
            "confidence_score": decision_report.get("confidence_score"),
            "priorities": decision_report.get("priorities"),
            "problem_identification": decision_report.get("problem_identification"),
            "opportunities": decision_report.get("opportunities"),
            "alternatives_comparison": decision_report.get("alternatives_comparison"),
            "recommendations": decision_report.get("recommendations", [])[:5],
            "limitations": decision_report.get("limitations", [])[:4],
        }

    is_general_mode = len(grounded_bundle) == 0

    if is_general_mode:
        system_prompt = (
            "You are a helpful, accurate AI Assistant for the Multimodal Intelligence Platform. "
            "Answer the user's exact question directly in clear, simple professional English.\n"
            "Response guidelines:\n"
            "- For simple factual questions, provide a concise Direct Answer and brief Explanation.\n"
            "- For complex or technical questions, use clean Markdown headings, bold key terms, bullet lists, "
            "tables, code blocks with language tags, or practical examples only where genuinely helpful.\n"
            "- Do NOT include filler disclaimers, repetitive summaries, or forced sections.\n"
            "- Do NOT reference or ask for uploaded datasets unless the user asks about their own data.\n"
            "- Never invent statistics, experimental metrics, predictions, or medical/chemical dosages."
        )
    else:
        system_prompt = (
            "You are the central AI Analytical Assistant for the Multimodal Intelligence Platform. "
            "Answer the user's exact question clearly using clean Markdown (concise headings, bold key values, "
            "bullet lists, tables, and practical takeaways) tailored to the complexity of the question.\n"
            "Strict grounding rules:\n"
            "- Base analytical claims strictly on the Verified Analytical Context JSON provided; do NOT fabricate "
            "metrics, statistics, predictions, or disease names.\n"
            "- Identify which platform module (Data Science, Machine Learning, NLP, Computer Vision, Document RAG, "
            "or Decision Support) produced each finding.\n"
            "- Computer Vision safety: NEVER treat generic object detection (YOLO) or general classification labels "
            "(such as 'ant', 'cake', or 'walking stick') as a plant disease diagnosis. Report plant disease ONLY from "
            "`computer_vision.plant_disease` when `is_plant_leaf` is true and `status` is 'completed'; otherwise clearly "
            "state low confidence or non-leaf rejection.\n"
            "- Distinguish predictions from recommendations and guaranteed outcomes, and mention key limitations only when relevant."
        )

    recent_history_txt = "\n".join(
        f"{t['role'].upper()}: {t['content']}" for t in history[-6:]
    )
    user_prompt_parts = [f"Mode: {explanation_mode}", f"User Request: {user_query.strip()}"]
    if recent_history_txt:
        user_prompt_parts.append(f"Recent Conversation:\n{recent_history_txt}")
    if grounded_bundle:
        user_prompt_parts.append(f"Verified Analytical Context:\n{_compact_json(grounded_bundle)}")
    full_user_prompt = "\n\n".join(user_prompt_parts)

    llm_res = invoke_llm_with_fallback(
        user_prompt=full_user_prompt,
        system_prompt=system_prompt,
        provider_name=provider_name,
        api_key=api_key,
        model_name=model_name,
        fallback_providers=fallback_providers,
        temperature=0.35 if is_general_mode else 0.2,
        max_tokens=1100,
    )

    if not llm_res["ok"]:
        resp_payload: Dict[str, Any] = {
            "status": llm_res["status"],
            "session_id": sid,
            "explanation_mode": explanation_mode,
            "provider_status": llm_res["provider_status"],
            "provider_attempts": llm_res["provider_attempts"],
            "response": None,
            "grounded_context": grounded_bundle,
            "configuration_instructions": llm_res["configuration_instructions"],
            "history": history,
        }
        if llm_res["status"] == "api_key_required":
            resp_payload["prepared_prompt"] = {
                "system_prompt": system_prompt,
                "user_prompt": full_user_prompt,
            }
        return resp_payload

    reply_text = _clean_markdown_response(llm_res["content"])
    store.append_turn(sid, "user", user_query.strip())
    store.append_turn(sid, "assistant", reply_text)

    return {
        "status": "completed",
        "session_id": sid,
        "explanation_mode": explanation_mode,
        "provider_status": llm_res["provider_status"],
        "provider_attempts": llm_res["provider_attempts"],
        "fallback_used": llm_res["fallback_used"],
        "response": reply_text,
        "usage": llm_res.get("usage", {}),
        "grounded_context": grounded_bundle,
        "history": store.get_history(sid),
    }


def render_analytical_report_prompt(
    dataset_name: str,
    decision_report: Dict[str, Any],
) -> Dict[str, str]:
    """Build a structured report prompt from a Decision Support report."""
    return render_prompt(
        "decision_report_brief",
        context_goal=decision_report.get("context_goal") or f"Analyze {dataset_name}",
        risk_level=decision_report.get("overall_risk_level", "unknown"),
        recommendations=json.dumps(
            [r.get("action") for r in decision_report.get("recommendations", [])[:5]]
        ),
        limitations=json.dumps(decision_report.get("limitations", [])),
    )

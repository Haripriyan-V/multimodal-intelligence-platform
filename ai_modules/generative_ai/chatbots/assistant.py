"""Generative AI assistant, grounded explanation builder, and conversation context manager."""

from __future__ import annotations

from datetime import datetime, timezone
import json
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


def _compact_json(data: Any, max_chars: int = 2400) -> str:
    txt = json.dumps(data, indent=2, default=str)
    return txt[:max_chars] + ("\n... [truncated]" if len(txt) > max_chars else "")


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
    nlp_result: Optional[Dict[str, Any]] = None,
    vision_result: Optional[Dict[str, Any]] = None,
    decision_report: Optional[Dict[str, Any]] = None,
    fallback_providers: Optional[Sequence[Tuple[str, Optional[str], Optional[str]]]] = None,
) -> Dict[str, Any]:
    """Execute grounded AI assistant / explanation workflow with honest credential checks."""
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
            "analytical_summary": eda_summary.get("analytical_summary"),
            "strong_correlations": eda_summary.get("correlations", {}).get("strong_correlations", [])[:5],
        }
    if ml_result:
        grounded_bundle["machine_learning"] = {
            "model_id": ml_result.get("model_id"),
            "task_type": ml_result.get("task_type"),
            "algorithm": ml_result.get("algorithm"),
            "metrics": ml_result.get("metrics"),
            "feature_importances": ml_result.get("feature_importances", [])[:6],
        }
    if nlp_result:
        grounded_bundle["nlp"] = {
            "sentiment": nlp_result.get("sentiment"),
            "ner_counts": nlp_result.get("ner", {}).get("entity_counts"),
            "summarization": nlp_result.get("summarization"),
            "classification": nlp_result.get("classification"),
        }
    if vision_result:
        grounded_bundle["computer_vision"] = {
            "classification": vision_result.get("classification") or vision_result.get("predictions"),
            "detection_counts": vision_result.get("class_counts") or vision_result.get("aggregate_object_counts"),
            "segmentation_summary": vision_result.get("summary"),
        }
    if decision_report:
        grounded_bundle["decision_support"] = {
            "overall_risk_level": decision_report.get("overall_risk_level"),
            "confidence_score": decision_report.get("confidence_score"),
            "recommendations": [r.get("title") for r in decision_report.get("recommendations", [])[:5]],
        }

    system_prompt = (
        "You are the AI Analytical Assistant for the Multimodal Intelligence Platform. "
        "Base every statement strictly on the verified JSON analytical outputs provided. "
        "Never invent metrics, predictions, or guaranteed financial outcomes. Explicitly note limitations."
    )

    recent_history_txt = "\n".join(
        f"{t['role'].upper()}: {t['content']}" for t in history[-6:]
    )
    user_prompt_parts = [f"Mode: {explanation_mode}", f"User Request: {user_query.strip()}"]
    if recent_history_txt:
        user_prompt_parts.append(f"Recent Conversation:\n{recent_history_txt}")
    if grounded_bundle:
        user_prompt_parts.append(f"Verified Analytical Context:\n{_compact_json(grounded_bundle)}")
    else:
        user_prompt_parts.append(
            "Verified Analytical Context: None attached (answer only general methodology or ask user to select a dataset/model)."
        )
    full_user_prompt = "\n\n".join(user_prompt_parts)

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
    llm_out: Optional[Dict[str, Any]] = None
    used_provider_status: Optional[Dict[str, Any]] = None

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
                prompt=full_user_prompt,
                system_prompt=system_prompt,
                temperature=0.2,
                max_tokens=550,
            )
            used_provider_status = p_status
            attempts.append({"provider": p_name, "status": "completed"})
            break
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
                    f"(quota/billing credits exhausted or rate limit reached). "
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

    if llm_out is None:
        resp_payload: Dict[str, Any] = {
            "status": last_error_status or "api_key_required",
            "session_id": sid,
            "explanation_mode": explanation_mode,
            "provider_status": last_provider_status,
            "provider_attempts": attempts,
            "response": None,
            "grounded_context": grounded_bundle,
            "configuration_instructions": last_error_msg,
            "history": history,
        }
        if last_error_status == "api_key_required":
            resp_payload["prepared_prompt"] = {
                "system_prompt": system_prompt,
                "user_prompt": full_user_prompt,
            }
        return resp_payload

    reply_text = llm_out["content"].strip()
    store.append_turn(sid, "user", user_query.strip())
    store.append_turn(sid, "assistant", reply_text)

    return {
        "status": "completed",
        "session_id": sid,
        "explanation_mode": explanation_mode,
        "provider_status": used_provider_status or last_provider_status,
        "provider_attempts": attempts,
        "fallback_used": len(attempts) > 1,
        "response": reply_text,
        "usage": llm_out.get("usage", {}),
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

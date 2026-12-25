"""Comprehensive integration tests for the Unified AI Assistant, Cross-Module Routing, and Decision Support."""

from __future__ import annotations

from pathlib import Path
import shutil
from types import SimpleNamespace
from typing import Any, Dict, List

from fastapi.testclient import TestClient
import httpx
import numpy as np

from ai_modules.decision_support import build_decision_report
from ai_modules.generative_ai import (
    ASSISTANT_MODES,
    INTENT_CATEGORIES,
    classify_query_intent,
    get_conversation_store,
)
from ai_modules.generative_ai.chatbots.assistant import _clean_markdown_response
from ai_modules.generative_ai.llm.provider import BaseLLMProvider
from ai_modules.nlp import compute_text_similarity
from backend.config.settings import Settings, get_settings
from backend.main import create_app
from backend.services.ml_service import MLService

FIXTURES_VISION = Path("tests/fixtures/vision")
PRETRAINED_DIR = Path("models/pretrained")


class _StubLLMProvider(BaseLLMProvider):
    """Deterministic offline LLM provider double for tests."""

    def __init__(
        self,
        provider_name: str,
        model_name: str,
        fail: bool = False,
        captured: List[Dict[str, Any]] | None = None,
    ):
        self.provider_name = provider_name
        self.model_name = model_name
        self.fail = fail
        self.captured = captured if captured is not None else []

    def is_configured(self) -> bool:
        return True

    def status(self) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "model": self.model_name,
            "configured": True,
            "required_env_var": f"{self.provider_name.upper()}_API_KEY",
        }

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 700,
    ) -> Dict[str, Any]:
        self.captured.append(
            {
                "provider": self.provider_name,
                "system_prompt": system_prompt or "",
                "user_prompt": prompt,
            }
        )
        if self.fail:
            req = httpx.Request("POST", "https://stub.invalid/v1/chat")
            raise httpx.HTTPStatusError(
                f"Simulated rate limit for {self.provider_name}",
                request=req,
                response=httpx.Response(429, request=req),
            )
        return {
            "content": f"[{self.provider_name}:{self.model_name}] Synthesized response for: {prompt.splitlines()[-1][:120]}",
            "usage": {"total_tokens": 42},
        }


def _make_test_app_and_client(tmp_path: Path):
    datasets_dir = tmp_path / "datasets"
    sample_src = Path("datasets/sample")
    if sample_src.is_dir():
        shutil.copytree(sample_src, datasets_dir / "sample", dirs_exist_ok=True)

    models_dir = tmp_path / "models"
    pretrained_target = models_dir / "pretrained"
    pretrained_target.mkdir(parents=True, exist_ok=True)
    for item_name in ("plant_disease_leaf_gate.json", "plant_disease_mobilenet_v2", "yolov8n.pt"):
        src = PRETRAINED_DIR / item_name
        dst = pretrained_target / item_name
        if src.is_dir():
            shutil.copytree(src, dst, dirs_exist_ok=True)
        elif src.is_file():
            shutil.copy2(src, dst)

    settings = Settings(
        datasets_dir=datasets_dir,
        dataset_cache_dir=datasets_dir / "cache",
        models_dir=models_dir,
        database_url=f"sqlite:///{tmp_path / 'test_unified.db'}",
        openai_api_key="test-openai-key",
        groq_api_key="test-groq-key",
    )
    app = create_app(settings=settings)
    app.dependency_overrides[get_settings] = lambda: settings
    return app, TestClient(app), settings


def test_intent_router_distinguishes_conceptual_vs_execution():
    conceptual_queries = [
        ("What is Artificial Intelligence?", "general_knowledge"),
        ("Explain cloud computing.", "general_knowledge"),
        ("Write a Python program to reverse a string.", "programming_technical"),
        ("Explain missing values.", "data_science"),
        ("What is exploratory data analysis?", "data_science"),
        ("Explain Random Forest", "machine_learning"),
        ("What is tokenization?", "nlp"),
        ("Explain image segmentation", "computer_vision"),
        ("Explain business intelligence.", "business_intelligence"),
    ]
    for query, expected_intent in conceptual_queries:
        dec = classify_query_intent(
            query=query,
            mode="auto",
            has_dataset=True,
            has_model=True,
            has_vision_result=True,
            has_nlp_result=True,
            has_rag_docs=True,
        )
        assert dec.is_conceptual is True, f"Expected conceptual for: {query}"
        assert dec.requires_execution is False, f"Unexpected execution for: {query}"
        assert dec.target_modules == [], f"Unexpected module attach for: {query}"
        assert dec.intent == expected_intent

    ds_exec = classify_query_intent("Analyze my uploaded CSV", mode="auto", has_dataset=True)
    assert ds_exec.intent == "dataset_analysis"
    assert ds_exec.target_modules == ["data_science"]

    ds_summary = classify_query_intent("Explain dataset summary", mode="auto", has_dataset=True)
    assert ds_summary.intent == "dataset_analysis"
    assert ds_summary.target_modules == ["data_science"]

    ml_cmp = classify_query_intent("Compare the ML models I trained", mode="auto", has_model=True)
    assert ml_cmp.intent == "machine_learning"
    assert "machine_learning" in ml_cmp.target_modules

    nlp_exec = classify_query_intent(
        "Analyze the sentiment of this customer review: Great product and fast shipping!",
        mode="auto",
    )
    assert nlp_exec.intent == "nlp"
    assert nlp_exec.target_modules == ["nlp"]

    dec_exec = classify_query_intent("What should the business do next?", mode="auto", has_dataset=True)
    assert dec_exec.intent == "decision_support"
    assert "decision_support" in dec_exec.target_modules

    cross_exec = classify_query_intent(
        "Combine my dataset analysis and image classification overall findings",
        mode="auto",
        has_dataset=True,
        has_vision_result=True,
    )
    assert cross_exec.intent == "multimodal_analysis"
    assert "data_science" in cross_exec.target_modules
    assert "computer_vision" in cross_exec.target_modules


def test_general_ai_without_dataset_and_provider_fallback(tmp_path: Path, monkeypatch):
    _, client, _ = _make_test_app_and_client(tmp_path)
    captured: List[Dict[str, Any]] = []

    def _mock_get_provider(provider: str = "openai", api_key=None, model_name=None):
        p = provider.strip().lower()
        if p == "openai":
            return _StubLLMProvider("openai", "gpt-4o-mini", fail=True, captured=captured)
        if p == "groq":
            return _StubLLMProvider("groq", "llama-3.1-8b-instant", fail=False, captured=captured)
        return _StubLLMProvider(p, model_name or "stub", fail=True, captured=captured)

    monkeypatch.setattr("ai_modules.generative_ai.chatbots.assistant.get_llm_provider", _mock_get_provider)
    monkeypatch.setattr("backend.services.assistant_router_service.get_llm_provider", _mock_get_provider)

    for q in (
        "What is Artificial Intelligence?",
        "Explain cloud computing.",
        "Write a Python program to check prime numbers.",
    ):
        resp = client.post(
            "/api/v1/ai/genai/assistant",
            json={"query": q, "mode": "auto", "provider": "openai", "enable_fallback": True},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "completed"
        assert body["fallback_used"] is True
        assert body["provider_status"]["provider"] == "groq"
        assert body["routing"]["is_conceptual"] is True
        assert body["routing"]["executed_modules"] == []
        assert body["grounded_context"] == {}

    assert all("Verified Analytical Context" not in c["user_prompt"] for c in captured)
    assert all("dataset_context" not in c["user_prompt"] for c in captured)


def test_data_science_conceptual_vs_csv_analysis(tmp_path: Path, monkeypatch):
    _, client, _ = _make_test_app_and_client(tmp_path)
    captured: List[Dict[str, Any]] = []

    def _mock_get_provider(provider: str = "openai", api_key=None, model_name=None):
        return _StubLLMProvider(provider, "stub-model", fail=False, captured=captured)

    monkeypatch.setattr("ai_modules.generative_ai.chatbots.assistant.get_llm_provider", _mock_get_provider)
    monkeypatch.setattr("backend.services.assistant_router_service.get_llm_provider", _mock_get_provider)

    # Conceptual question WITH an active dataset_id must NOT attach dataset context
    r_concept = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Explain missing values.",
            "mode": "auto",
            "provider": "openai",
            "dataset_id": "sample:housing_metrics_sample.csv",
        },
    )
    assert r_concept.status_code == 200
    b_concept = r_concept.json()
    assert b_concept["routing"]["is_conceptual"] is True
    assert b_concept["routing"]["executed_modules"] == []
    assert b_concept["grounded_context"] == {}

    # Dataset analysis question MUST execute Data Science EDA
    r_ds = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Analyze my uploaded CSV and explain the correlations in it.",
            "mode": "auto",
            "provider": "openai",
            "dataset_id": "sample:housing_metrics_sample.csv",
        },
    )
    assert r_ds.status_code == 200
    b_ds = r_ds.json()
    assert b_ds["routing"]["intent"] == "dataset_analysis"
    assert "data_science" in b_ds["routing"]["executed_modules"]
    assert b_ds["module_outputs"]["data_science"]["overview"]["rows"] == 24


def test_machine_learning_compare_and_live_prediction(tmp_path: Path, monkeypatch):
    _, client, settings = _make_test_app_and_client(tmp_path)
    ml_service = MLService(settings)

    t1 = ml_service.train(
        dataset_id="sample:housing_metrics_sample.csv",
        task_type="regression",
        target_column="property_price",
        algorithm="linear_regression",
    )
    t2 = ml_service.train(
        dataset_id="sample:housing_metrics_sample.csv",
        task_type="regression",
        target_column="property_price",
        algorithm="random_forest",
    )
    assert t1["model_id"] and t2["model_id"]

    _stub = lambda provider="openai", api_key=None, model_name=None: _StubLLMProvider(provider, "stub")
    monkeypatch.setattr("ai_modules.generative_ai.chatbots.assistant.get_llm_provider", _stub)
    monkeypatch.setattr("backend.services.assistant_router_service.get_llm_provider", _stub)

    r_cmp = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Compare the ML models I trained and explain which performed better.",
            "mode": "auto",
            "provider": "openai",
            "model_id": t2["model_id"],
        },
    )
    assert r_cmp.status_code == 200
    b_cmp = r_cmp.json()
    assert "machine_learning" in b_cmp["routing"]["executed_modules"]
    assert len(b_cmp["module_outputs"]["machine_learning"]["compared_models"]) >= 2

    sample_record = {
        "area_sqft": 1850,
        "bedrooms": 3,
        "bathrooms": 2,
        "house_age_years": 12,
        "distance_city_km": 6.5,
        "neighborhood": "Midtown",
    }
    r_pred = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Predict the house value for this record",
            "mode": "machine_learning",
            "provider": "openai",
            "model_id": t2["model_id"],
            "prediction_records": [sample_record],
        },
    )
    assert r_pred.status_code == 200
    b_pred = r_pred.json()
    pred_out = b_pred["module_outputs"]["machine_learning"]["prediction"]
    assert pred_out is not None
    assert len(pred_out["predictions"]) == 1
    assert isinstance(pred_out["predictions"][0]["prediction"], (int, float))


def test_nlp_live_execution_and_similarity(tmp_path: Path, monkeypatch):
    _, client, _ = _make_test_app_and_client(tmp_path)
    monkeypatch.setattr(
        "ai_modules.generative_ai.chatbots.assistant.get_llm_provider",
        lambda provider="openai", api_key=None, model_name=None: _StubLLMProvider(provider, "stub"),
    )

    sim = compute_text_similarity(
        "Tomato plants developed brown concentric spots on older leaves.",
        "Brown concentric lesions appeared across lower tomato leaves.",
    )
    assert sim["similarity_score"] > 0.1
    assert sim["method"] == "sklearn:tfidf_cosine"

    r_nlp = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Analyze the sentiment of this customer review: Excellent cloud reliability, fast support, and clean dashboard analytics!",
            "mode": "auto",
            "provider": "openai",
            "compare_text": "Clean analytics dashboard with reliable uptime and responsive support.",
        },
    )
    assert r_nlp.status_code == 200
    body = r_nlp.json()
    assert body["routing"]["intent"] == "nlp"
    assert "nlp" in body["routing"]["executed_modules"]
    nlp_out = body["module_outputs"]["nlp"]
    assert nlp_out["sentiment"]["label"] in {"positive", "neutral", "negative"}
    assert "language" in nlp_out
    assert "similarity" in nlp_out


def test_computer_vision_plant_leaf_and_non_leaf_via_assistant_upload(tmp_path: Path, monkeypatch):
    _, client, _ = _make_test_app_and_client(tmp_path)
    monkeypatch.setattr(
        "ai_modules.generative_ai.chatbots.assistant.get_llm_provider",
        lambda provider="openai", api_key=None, model_name=None: _StubLLMProvider(provider, "stub"),
    )

    leaf_bytes = (FIXTURES_VISION / "potato_early_blight.jpg").read_bytes()
    r_leaf = client.post(
        "/api/v1/ai/genai/assistant/upload",
        data={"query": "What disease is visible in this potato leaf?", "mode": "auto", "provider": "openai"},
        files={"image_file": ("potato_early_blight.jpg", leaf_bytes, "image/jpeg")},
    )
    assert r_leaf.status_code == 200
    b_leaf = r_leaf.json()
    assert b_leaf["routing"]["intent"] == "computer_vision"
    assert "computer_vision" in b_leaf["routing"]["executed_modules"]
    plant = b_leaf["module_outputs"]["computer_vision"]["plant_disease"]
    assert plant["is_plant_leaf"] is True
    assert plant["plant_species"] == "Potato"
    assert plant["disease_name"] == "Early Blight"

    food_bytes = (FIXTURES_VISION / "ood_food.jpg").read_bytes()
    r_food = client.post(
        "/api/v1/ai/genai/assistant/upload",
        data={"query": "Identify disease in this leaf", "mode": "auto", "provider": "openai"},
        files={"image_file": ("ood_food.jpg", food_bytes, "image/jpeg")},
    )
    assert r_food.status_code == 200
    b_food = r_food.json()
    plant_food = b_food["module_outputs"]["computer_vision"]["plant_disease"]
    assert plant_food["is_plant_leaf"] is False
    assert plant_food["status"] == "no_leaf_detected"
    assert plant_food["disease_name"] is None


def test_document_rag_independent_from_general_ai(tmp_path: Path, monkeypatch):
    _, client, _ = _make_test_app_and_client(tmp_path)
    monkeypatch.setattr(
        "ai_modules.generative_ai.chatbots.assistant.get_llm_provider",
        lambda provider="openai", api_key=None, model_name=None: _StubLLMProvider(provider, "stub"),
    )
    monkeypatch.setattr(
        "ai_modules.generative_ai.rag.pipeline.get_llm_provider",
        lambda provider="openai", api_key=None, model_name=None: _StubLLMProvider(provider, "stub"),
    )
    monkeypatch.setattr(
        "backend.services.assistant_router_service.get_llm_provider",
        lambda provider="openai", api_key=None, model_name=None: _StubLLMProvider(provider, "stub"),
    )
    # Force deterministic offline TF-IDF embeddings inside TextEmbedder for fast offline FAISS RAG test
    def _offline_st_fail(*args, **kwargs):
        raise RuntimeError("Offline test uses TF-IDF embedder fallback")

    monkeypatch.setattr("ai_modules.generative_ai.embeddings.embedder._load_sentence_transformer", _offline_st_fail)

    doc_text = (
        "Platform Operations Manual: Nightly automated backups run at 02:00 UTC to encrypted Amazon S3 buckets. "
        "Retention lasts 30 days across ap-south-1."
    ).encode("utf-8")

    up = client.post(
        "/api/v1/ai/rag/documents",
        data={"collection_id": "ops_test"},
        files=[("files", ("ops_manual.txt", doc_text, "text/plain"))],
    )
    assert up.status_code == 200
    assert up.json()["total_chunks"] >= 1

    # General AI question must NOT invoke RAG even when documents exist in collection
    r_gen = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "What is a REST API?",
            "mode": "auto",
            "provider": "openai",
            "collection_id": "ops_test",
        },
    )
    assert r_gen.status_code == 200
    assert r_gen.json()["routing"]["executed_modules"] == []

    # Document query routes to document_rag and retrieves citations
    r_rag = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Based on the document, when do nightly backups run?",
            "mode": "auto",
            "provider": "openai",
            "collection_id": "ops_test",
        },
    )
    assert r_rag.status_code == 200
    b_rag = r_rag.json()
    assert b_rag["routing"]["intent"] == "document_rag"
    assert "rag" in b_rag["routing"]["executed_modules"]
    assert len(b_rag["module_outputs"]["rag"]["sources"]) >= 1


def test_decision_support_priorities_and_alternatives(tmp_path: Path):
    report = build_decision_report(
        dataset_name="agri_field_trial.csv",
        context_goal="Protect potato yield under early blight pressure",
        priorities=["cost", "risk"],
        alternatives=[
            "Apply preventive airflow spacing and organic blight removal",
            "Full replacement planting across all plots",
            "No action and monitor quarterly",
        ],
        vision_result={
            "plant_disease": {
                "is_plant_leaf": True,
                "status": "predicted",
                "predicted_plant": "Potato",
                "predicted_disease": "Early Blight",
                "confidence": 0.94,
                "disease_detected": True,
                "recommendations": ["Remove infected lower leaves and improve spacing airflow."],
            }
        },
    )
    assert report["priorities"] == ["cost", "risk"]
    assert len(report["problem_identification"]) >= 1
    alts = report["alternatives_comparison"]["alternatives"]
    assert len(alts) == 3
    scores = [a["weighted_score"] for a in alts]
    assert scores == sorted(scores, reverse=True)
    assert all("reasoning" in rec and "expected_outcome" in rec for rec in report["recommendations"])

    _, client, _ = _make_test_app_and_client(tmp_path)
    resp = client.post(
        "/api/v1/decision-support/generate",
        json={
            "dataset_id": "sample:housing_metrics_sample.csv",
            "context_goal": "Optimize operational maintenance cost and risk",
            "priorities": ["cost", "risk"],
            "alternatives": ["Targeted predictive inspection", "Blanket schedule overhaul"],
        },
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["priorities"] == ["cost", "risk"]
    assert len(body["alternatives_comparison"]["alternatives"]) == 2


def test_cross_module_synthesis_and_capabilities(tmp_path: Path, monkeypatch):
    _, client, settings = _make_test_app_and_client(tmp_path)
    get_conversation_store().clear("cross_mod_sess")

    ml_service = MLService(settings)
    trained = ml_service.train(
        dataset_id="sample:housing_metrics_sample.csv",
        task_type="regression",
        target_column="property_price",
        algorithm="linear_regression",
    )

    monkeypatch.setattr(
        "ai_modules.generative_ai.chatbots.assistant.get_llm_provider",
        lambda provider="openai", api_key=None, model_name=None: _StubLLMProvider(provider, "stub"),
    )

    caps = client.get("/api/v1/ai/capabilities").json()
    assert caps["generative_ai"]["assistant_modes"] == list(ASSISTANT_MODES)
    assert caps["generative_ai"]["intent_categories"] == list(INTENT_CATEGORIES)

    r_cross = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Combine my dataset analysis, machine learning model, sentiment output, and image classification overall findings and suggest next steps.",
            "mode": "cross_module",
            "provider": "openai",
            "session_id": "cross_mod_sess",
            "dataset_id": "sample:housing_metrics_sample.csv",
            "model_id": trained["model_id"],
            "priorities": ["accuracy", "risk"],
            "nlp_result": {"sentiment": {"sentiment": "positive", "confidence": 0.88}},
            "vision_result": {
                "plant_disease": {
                    "is_plant_leaf": True,
                    "predicted_plant": "Potato",
                    "predicted_disease": "Early Blight",
                    "confidence": 0.91,
                }
            },
        },
    )
    assert r_cross.status_code == 200
    b_cross = r_cross.json()
    assert b_cross["routing"]["intent"] == "multimodal_analysis"
    executed = set(b_cross["routing"]["executed_modules"])
    assert {"data_science", "machine_learning", "nlp", "computer_vision", "decision_support"}.issubset(executed)
    assert len(b_cross["module_outputs"]["decision_support"]["recommendations"]) >= 1
    assert len(b_cross["history"]) == 2


def test_prompt_scenarios_mango_leaf_business_pdf_and_markdown_cleanup(tmp_path: Path, monkeypatch):
    _, client, settings = _make_test_app_and_client(tmp_path)
    captured: List[Dict[str, Any]] = []

    def _mock_get_provider(provider: str = "openai", api_key=None, model_name=None):
        return _StubLLMProvider(provider, "stub", fail=False, captured=captured)

    monkeypatch.setattr("ai_modules.generative_ai.chatbots.assistant.get_llm_provider", _mock_get_provider)
    monkeypatch.setattr("ai_modules.generative_ai.rag.pipeline.get_llm_provider", _mock_get_provider)
    monkeypatch.setattr("backend.services.assistant_router_service.get_llm_provider", _mock_get_provider)
    monkeypatch.setattr(
        "ai_modules.generative_ai.embeddings.embedder._load_sentence_transformer",
        lambda *a, **kw: (_ for _ in ()).throw(RuntimeError("offline TF-IDF")),
    )

    ml_service = MLService(settings)
    trained = ml_service.train(
        dataset_id="sample:housing_metrics_sample.csv",
        task_type="regression",
        target_column="property_price",
        algorithm="linear_regression",
    )

    # 1. General horticulture question must NOT leak active CSV or plant-leaf session data
    r_mango = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "What are the best conditions for growing mango?",
            "mode": "auto",
            "provider": "openai",
            "selected_modules": ["data_science", "machine_learning"],
            "dataset_id": "sample:housing_metrics_sample.csv",
            "model_id": trained["model_id"],
        },
    )
    assert r_mango.status_code == 200
    b_mango = r_mango.json()
    assert b_mango["routing"]["intent"] == "general_knowledge"
    assert b_mango["routing"]["is_conceptual"] is True
    assert b_mango["routing"]["executed_modules"] == []
    assert b_mango["grounded_context"] == {}

    # 2. Missing values in my dataset -> Data Science
    r_missing = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "What are the missing values in my dataset?",
            "mode": "auto",
            "provider": "openai",
            "dataset_id": "sample:housing_metrics_sample.csv",
        },
    )
    assert r_missing.status_code == 200
    assert r_missing.json()["routing"]["executed_modules"] == ["data_science"]

    # 3 & 4. Conceptual ML & NLP questions -> General LLM, no execution
    for q, exp_intent in (
        ("Explain how Random Forest works.", "machine_learning"),
        ("What is sentiment analysis?", "nlp"),
    ):
        r_c = client.post(
            "/api/v1/ai/genai/assistant",
            json={"query": q, "mode": "auto", "provider": "openai", "dataset_id": "sample:housing_metrics_sample.csv"},
        )
        assert r_c.status_code == 200
        assert r_c.json()["routing"]["intent"] == exp_intent
        assert r_c.json()["routing"]["is_conceptual"] is True
        assert r_c.json()["routing"]["executed_modules"] == []

    # 5. "Explain the disease detected in my uploaded leaf image." using session vision_result
    r_leaf = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Explain the disease detected in my uploaded leaf image.",
            "mode": "auto",
            "provider": "openai",
            "vision_result": {
                "plant_disease": {
                    "status": "completed",
                    "is_plant_leaf": True,
                    "plant_species": "Potato",
                    "disease_name": "Early Blight",
                    "confidence": 0.96,
                }
            },
        },
    )
    assert r_leaf.status_code == 200
    b_leaf = r_leaf.json()
    assert b_leaf["routing"]["intent"] == "computer_vision"
    assert "computer_vision" in b_leaf["routing"]["executed_modules"]

    # 6. "What actions should a business take based on these results?" -> Decision Support
    r_biz = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "What actions should a business take based on these results?",
            "mode": "auto",
            "provider": "openai",
            "dataset_id": "sample:housing_metrics_sample.csv",
            "model_id": trained["model_id"],
        },
    )
    assert r_biz.status_code == 200
    assert r_biz.json()["routing"]["intent"] == "decision_support"
    assert "decision_support" in r_biz.json()["routing"]["executed_modules"]

    # 7. "Combine my dataset analysis and ML prediction to provide recommendations." -> Cross-module
    r_comb = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Combine my dataset analysis and ML prediction to provide recommendations.",
            "mode": "auto",
            "provider": "openai",
            "dataset_id": "sample:housing_metrics_sample.csv",
            "model_id": trained["model_id"],
        },
    )
    assert r_comb.status_code == 200
    comb_exec = set(r_comb.json()["routing"]["executed_modules"])
    assert {"data_science", "machine_learning", "decision_support"}.issubset(comb_exec)

    # 8. "Summarize my uploaded PDF." -> Document RAG
    up = client.post(
        "/api/v1/ai/rag/documents",
        data={"collection_id": "pdf_summary_test"},
        files=[("files", ("annual_report.txt", b"Annual revenue increased 18 percent due to regional expansion.", "text/plain"))],
    )
    assert up.status_code == 200
    r_pdf = client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Summarize my uploaded PDF.",
            "mode": "auto",
            "provider": "openai",
            "collection_id": "pdf_summary_test",
        },
    )
    assert r_pdf.status_code == 200
    assert r_pdf.json()["routing"]["intent"] == "document_rag"
    assert "rag" in r_pdf.json()["routing"]["executed_modules"]

    # 9. Markdown sanitization preserves headings/code cleanly while fixing malformed edges
    cleaned = _clean_markdown_response("---\n\n###Direct Answer\n\n\n**Key**: value\n```python\nprint(1)\n---")
    assert cleaned.startswith("### Direct Answer")
    assert "\n\n\n" not in cleaned
    assert cleaned.endswith("```")


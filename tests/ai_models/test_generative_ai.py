"""Tests for Phase 5 Generative AI assistant, dataset querying, and controlled provider doubles."""

from pathlib import Path
import pandas as pd
import pytest

from ai_modules.generative_ai import (
    build_dataset_query_context,
    get_conversation_store,
    run_grounded_assistant,
)


def test_dataset_query_context_and_unconfigured_honesty():
    df = pd.DataFrame(
        {
            "revenue": [100.0, 200.0, 300.0],
            "region": ["North", "South", "North"],
        }
    )
    ctx = build_dataset_query_context(df, "sales.csv", "What is average revenue by region?")
    assert "revenue" in ctx["matched_columns"]
    assert ctx["column_profiles"]["revenue"]["mean"] == 200.0

    res = run_grounded_assistant(
        user_query="Explain revenue summary",
        provider_name="openai",
        api_key="your-openai-api-key",
        dataset_context=ctx,
    )
    assert res["status"] == "api_key_required"
    assert res["response"] is None
    assert "OPENAI_API_KEY" in res["configuration_instructions"]
    assert res["grounded_context"]["dataset_context"]["rows"] == 3


def test_grounded_assistant_with_controlled_provider_double(monkeypatch):
    class FakeConfiguredProvider:
        provider_name = "openai"

        def is_configured(self):
            return True

        def status(self):
            return {"provider": "openai", "model_name": "test-double", "configured": True}

        def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=550):
            assert "Verified Analytical Context" in prompt
            return {
                "provider": "openai",
                "model_name": "test-double",
                "content": "Grounded explanation based on supplied EDA and ML metrics.",
                "usage": {"total_tokens": 42},
            }

    monkeypatch.setattr(
        "ai_modules.generative_ai.chatbots.assistant.get_llm_provider",
        lambda **kwargs: FakeConfiguredProvider(),
    )
    sid = "test_session_conv"
    get_conversation_store().clear(sid)

    res = run_grounded_assistant(
        user_query="Summarize the ML model",
        session_id=sid,
        ml_result={"model_id": "m1", "task_type": "regression", "algorithm": "ridge", "metrics": {"r2": 0.9}},
    )
    assert res["status"] == "completed"
    assert "Grounded explanation" in res["response"]
    assert len(res["history"]) == 2
    get_conversation_store().clear(sid)


def test_grounded_assistant_handles_provider_http_error(monkeypatch):
    import httpx

    class QuotaExceededProvider:
        provider_name = "openai"

        def is_configured(self):
            return True

        def status(self):
            return {"provider": "openai", "model_name": "gpt-4o-mini", "configured": True}

        def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=550):
            req = httpx.Request("POST", "https://api.openai.com/v1/chat/completions")
            resp = httpx.Response(
                429,
                request=req,
                json={"error": {"message": "You have no credits remaining."}},
            )
            raise httpx.HTTPStatusError("429 Too Many Requests", request=req, response=resp)

    monkeypatch.setattr(
        "ai_modules.generative_ai.chatbots.assistant.get_llm_provider",
        lambda **kwargs: QuotaExceededProvider(),
    )
    res = run_grounded_assistant(user_query="Explain data", session_id="err_sess")
    assert res["status"] == "provider_error"
    assert res["response"] is None
    assert "429" in res["configuration_instructions"]
    assert "no credits remaining" in res["configuration_instructions"]


def test_gemini_groq_openrouter_and_ollama_providers(monkeypatch):
    from ai_modules.generative_ai.llm.provider import get_llm_provider

    for pname in ("gemini", "groq", "openrouter", "ollama"):
        unconfigured = get_llm_provider(pname, api_key="")
        assert unconfigured.is_configured() is False

    class FakeHttpResp:
        def __init__(self, payload):
            self._payload = payload

        def raise_for_status(self):
            return None

        def json(self):
            return self._payload

    monkeypatch.setattr(
        "ai_modules.generative_ai.llm.provider.httpx.post",
        lambda url, **kwargs: FakeHttpResp(
            {"candidates": [{"content": {"parts": [{"text": "Gemini OK"}]}}]}
            if "generativelanguage.googleapis.com" in url
            else (
                {"message": {"content": "Ollama OK"}}
                if url.endswith("/api/chat")
                else {"choices": [{"message": {"content": "Chat OK"}}]}
            )
        ),
    )

    assert get_llm_provider("gemini", api_key="test-gemini-key-12345").generate("Hi")["content"] == "Gemini OK"
    assert get_llm_provider("groq", api_key="test-groq-key-12345").generate("Hi")["content"] == "Chat OK"
    assert get_llm_provider("openrouter", api_key="test-or-key-12345").generate("Hi")["content"] == "Chat OK"
    assert get_llm_provider("ollama", api_key="http://localhost:11434").generate("Hi")["content"] == "Ollama OK"


def test_rag_multi_document_faiss_retrieval_and_grounding(tmp_path: Path, monkeypatch):
    from ai_modules.generative_ai import RagDocumentIndex

    # Force offline deterministic TF-IDF fallback inside unit test so no network download occurs
    monkeypatch.setattr(
        "ai_modules.generative_ai.embeddings.embedder._load_sentence_transformer",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("offline unit test")),
    )

    rag = RagDocumentIndex(storage_dir=tmp_path / "rag")
    index_res = rag.add_uploaded_files(
        [
            (
                "quarterly_finance.txt",
                b"Acme Corporation Q4 revenue reached $4.5 million driven by cloud enterprise contracts.",
            ),
            (
                "operations_notes.md",
                b"Chicago warehouse automation reduced shipping delays by 22% during November.",
            ),
        ]
    )
    assert index_res["total_documents"] == 2
    assert index_res["total_chunks"] >= 2

    # Unrelated question must be rejected as insufficient evidence rather than hallucinated
    unrelated = rag.query("What is the recipe for chocolate cake?", min_score=0.25)
    assert unrelated["status"] == "insufficient_evidence"
    assert unrelated["grounded"] is False

    # Relevant question without API key returns api_key_required with real retrieved sources
    unconfigured = rag.query(
        "How much was Acme Corporation Q4 revenue?",
        min_score=0.05,
        provider_name="openai",
        api_key="",
    )
    assert unconfigured["status"] == "api_key_required"
    assert unconfigured["grounded"] is True
    assert any(s["filename"] == "quarterly_finance.txt" for s in unconfigured["sources"])

    # With controlled LLM double, returns grounded answer + citations
    class FakeRagProvider:
        def is_configured(self):
            return True

        def status(self):
            return {"provider": "openai", "model_name": "rag-double", "configured": True}

        def generate(self, prompt, system_prompt=None, temperature=0.1, max_tokens=500):
            assert "quarterly_finance.txt" in prompt
            return {"content": "Acme Q4 revenue reached $4.5 million [quarterly_finance.txt].", "usage": {}}

    monkeypatch.setattr(
        "ai_modules.generative_ai.rag.pipeline.get_llm_provider",
        lambda **kwargs: FakeRagProvider(),
    )
    grounded = rag.query(
        "How much was Acme Corporation Q4 revenue?",
        min_score=0.05,
        provider_name="openai",
        api_key="test-key",
    )
    assert grounded["status"] == "completed"
    assert "quarterly_finance.txt" in grounded["answer"]
    assert len(grounded["sources"]) >= 1


def test_genai_provider_fallback_chain(monkeypatch):
    class PrimaryUnconfigured:
        def is_configured(self):
            return False

        def status(self):
            return {"provider": "openai", "configured": False, "required_env_var": "OPENAI_API_KEY"}

    class FallbackGemini:
        def is_configured(self):
            return True

        def status(self):
            return {"provider": "gemini", "model_name": "gemini-test", "configured": True, "required_env_var": "GEMINI_API_KEY"}

        def generate(self, prompt, system_prompt=None, temperature=0.2, max_tokens=550):
            return {"content": "Fallback Gemini response.", "usage": {}}

    monkeypatch.setattr(
        "ai_modules.generative_ai.chatbots.assistant.get_llm_provider",
        lambda provider, **kwargs: PrimaryUnconfigured() if provider == "openai" else FallbackGemini(),
    )
    res = run_grounded_assistant(
        user_query="Summarize findings",
        provider_name="openai",
        fallback_providers=[("gemini", "fake-gemini-key", "gemini-test")],
        session_id="fb_sess",
    )
    assert res["status"] == "completed"
    assert res["fallback_used"] is True
    assert res["provider_status"]["provider"] == "gemini"
    get_conversation_store().clear("fb_sess")

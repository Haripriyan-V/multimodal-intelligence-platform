"""API tests for the FastAPI backend (Phase 4)."""

from io import BytesIO
from pathlib import Path
import shutil

from fastapi.testclient import TestClient
import pandas as pd
import pytest

from backend.config.settings import Settings, get_settings
from backend.main import create_app


@pytest.fixture
def api_client(tmp_path: Path):
    datasets_dir = tmp_path / "datasets"
    models_dir = tmp_path / "models"
    (datasets_dir / "sample").mkdir(parents=True, exist_ok=True)
    shutil.copy(
        Path("datasets/sample/customer_churn_sample.csv"),
        datasets_dir / "sample" / "customer_churn_sample.csv",
    )

    test_settings = Settings(
        datasets_dir=datasets_dir,
        models_dir=models_dir,
        debug=True,
    )
    app = create_app(test_settings)
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_health_endpoints(api_client: TestClient):
    root_res = api_client.get("/")
    res1 = api_client.get("/health")
    res2 = api_client.get("/api/v1/health")
    assert root_res.status_code == 200
    assert root_res.json()["api_v1_prefix"] == "/api/v1"
    assert res1.status_code == 200
    assert res2.status_code == 200
    assert res2.json()["status"] == "healthy"


def test_dataset_upload_list_preview_delete(api_client: TestClient):
    csv_bytes = b"x1,x2,label\n1,10,0\n2,20,1\n3,30,0\n4,40,1\n5,50,0\n6,60,1\n"
    upload_res = api_client.post(
        "/api/v1/datasets/upload",
        files={"file": ("mini.csv", csv_bytes, "text/csv")},
    )
    assert upload_res.status_code == 200
    payload = upload_res.json()
    dataset_id = payload["dataset_id"]
    assert payload["rows"] == 6
    assert payload["columns"] == 3

    list_res = api_client.get("/api/v1/datasets")
    assert list_res.status_code == 200
    ids = [d["dataset_id"] for d in list_res.json()["datasets"]]
    assert dataset_id in ids
    assert "sample:customer_churn_sample.csv" in ids

    preview_res = api_client.get(f"/api/v1/datasets/{dataset_id}/preview")
    assert preview_res.status_code == 200
    assert preview_res.json()["rows"] == 6

    download_res = api_client.get(f"/api/v1/datasets/{dataset_id}/download")
    assert download_res.status_code == 200
    assert b"x1,x2,label" in download_res.content

    del_res = api_client.delete(f"/api/v1/datasets/{dataset_id}")
    assert del_res.status_code == 200


def test_cors_allows_localhost_5174_and_excel_upload(api_client: TestClient):
    for origin in ("http://localhost:5174", "http://localhost:5175"):
        preflight = api_client.options(
            "/api/v1/datasets",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "GET",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers.get("access-control-allow-origin") == origin

    df = pd.DataFrame({"a": [1, 2, 3, 4, 5], "b": [10.5, 20.0, 30.5, 40.0, 50.5]})
    buf = BytesIO()
    df.to_excel(buf, index=False)
    buf.seek(0)
    xlsx_res = api_client.post(
        "/api/v1/datasets/upload",
        files={
            "file": (
                "sample_upload.xlsx",
                buf.getvalue(),
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
        headers={"Origin": "http://localhost:5174"},
    )
    assert xlsx_res.status_code == 200
    assert xlsx_res.headers.get("access-control-allow-origin") == "http://localhost:5174"
    ds_id = xlsx_res.json()["dataset_id"]
    assert xlsx_res.json()["rows"] == 5

    preview = api_client.get(f"/api/v1/datasets/{ds_id}/preview")
    assert preview.status_code == 200
    assert preview.json()["columns"] == 2

    api_client.delete(f"/api/v1/datasets/{ds_id}")


def test_eda_clean_ml_and_decision_support_flow(api_client: TestClient):
    dataset_id = "sample:customer_churn_sample.csv"

    eda_res = api_client.post(
        "/api/v1/analysis/eda",
        json={"dataset_id": dataset_id, "correlation_method": "pearson", "include_charts": True},
    )
    assert eda_res.status_code == 200
    eda_data = eda_res.json()
    assert eda_data["overview"]["rows"] == 30
    assert len(eda_data["charts"]["histograms"]) > 0

    clean_res = api_client.post(
        "/api/v1/analysis/clean",
        json={"dataset_id": dataset_id, "drop_duplicates": True, "missing_strategy": "auto"},
    )
    assert clean_res.status_code == 200
    cleaned_id = clean_res.json()["cleaned_dataset_id"]
    assert cleaned_id.startswith("processed:")

    chart_res = api_client.post(
        "/api/v1/analysis/chart",
        json={"dataset_id": dataset_id, "chart_type": "histogram", "column": "age"},
    )
    assert chart_res.status_code == 200
    assert len(chart_res.json()["image_base64_png"]) > 100

    train_res = api_client.post(
        "/api/v1/ml/train",
        json={
            "dataset_id": cleaned_id,
            "task_type": "classification",
            "algorithm": "logistic_regression",
            "target_column": "churn",
            "test_size": 0.2,
        },
    )
    assert train_res.status_code == 200
    model_id = train_res.json()["model_id"]
    assert "accuracy" in train_res.json()["metrics"]

    record = {
        "age": 27,
        "tenure_months": 3,
        "monthly_spend": 85.0,
        "support_tickets": 4,
        "contract_type": "Month-to-Month",
        "region": "South",
    }
    pred_res = api_client.post(
        "/api/v1/ml/predict",
        json={"model_id": model_id, "records": [record]},
    )
    assert pred_res.status_code == 200
    assert pred_res.json()["count"] == 1

    ds_res = api_client.post(
        "/api/v1/decision-support/generate",
        json={
            "dataset_id": cleaned_id,
            "model_id": model_id,
            "prediction_records": [record],
            "context_goal": "Reduce monthly customer churn",
        },
    )
    assert ds_res.status_code == 200
    report = ds_res.json()
    assert len(report["recommendations"]) >= 1
    assert len(report["limitations"]) >= 1
    assert report["overall_risk_level"] in {"low", "medium", "high"}


def test_backend_error_handling(api_client: TestClient):
    bad_upload = api_client.post(
        "/api/v1/datasets/upload",
        files={"file": ("notes.txt", b"not csv", "text/plain")},
    )
    assert bad_upload.status_code == 400

    missing_ds = api_client.get("/api/v1/datasets/raw:does_not_exist.csv/preview")
    assert missing_ds.status_code == 404

    bad_ds_req = api_client.post("/api/v1/decision-support/generate", json={})
    assert bad_ds_req.status_code == 400


def test_upload_size_limit_returns_413(tmp_path: Path):
    datasets_dir = tmp_path / "datasets"
    models_dir = tmp_path / "models"
    tiny_settings = Settings(
        datasets_dir=datasets_dir,
        models_dir=models_dir,
        max_upload_size_mb=0,
        debug=True,
    )
    app = create_app(tiny_settings)
    app.dependency_overrides[get_settings] = lambda: tiny_settings
    with TestClient(app) as client:
        res = client.post(
            "/api/v1/datasets/upload",
            files={"file": ("big.csv", b"a,b\n1,2\n", "text/csv")},
        )
        assert res.status_code == 413

        nlp_res = client.post(
            "/api/v1/ai/nlp/upload-analyze",
            files={"file": ("big.txt", b"hello world", "text/plain")},
        )
        assert nlp_res.status_code == 413

        img_res = client.post(
            "/api/v1/ai/vision/inspect",
            files={"file": ("big.png", b"123456", "image/png")},
        )
        assert img_res.status_code == 413

        mm_res = client.post(
            "/api/v1/multimodal/analyze",
            files={"image_file": ("big.png", b"123456", "image/png")},
        )
        assert mm_res.status_code == 413
    app.dependency_overrides.clear()


def test_rag_api_feature_engineering_sqlalchemy_and_jwt_auth(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(
        "ai_modules.generative_ai.embeddings.embedder._load_sentence_transformer",
        lambda *args, **kwargs: (_ for _ in ()).throw(RuntimeError("offline unit test")),
    )
    datasets_dir = tmp_path / "datasets"
    models_dir = tmp_path / "models"
    (datasets_dir / "sample").mkdir(parents=True, exist_ok=True)
    shutil.copy(
        Path("datasets/sample/customer_churn_sample.csv"),
        datasets_dir / "sample" / "customer_churn_sample.csv",
    )

    db_url = f"sqlite:///{(tmp_path / 'test_meta.db').as_posix()}"
    secure_settings = Settings(
        app_env="production",
        datasets_dir=datasets_dir,
        models_dir=models_dir,
        storage_backend="database",
        database_url=db_url,
        secret_key="super-secret-production-signing-key-for-tests",
        enable_auth=True,
        allowed_origins=["https://app.example.com"],
        debug=False,
        openai_api_key="",
        gemini_api_key="",
        groq_api_key="",
        openrouter_api_key="",
        huggingface_api_token="",
        ollama_base_url="",
    )
    app = create_app(secure_settings)
    app.dependency_overrides[get_settings] = lambda: secure_settings

    with TestClient(app) as client:
        # Unauthenticated protected route must return 401
        unauth = client.get("/api/v1/datasets")
        assert unauth.status_code == 401

        # Health & auth status remain accessible
        assert client.get("/api/v1/health").status_code == 200
        assert client.get("/api/v1/auth/status").json()["auth_enabled"] is True

        # Issue JWT token
        tok_res = client.post(
            "/api/v1/auth/token",
            json={"subject": "qa-tester", "api_secret": "super-secret-production-signing-key-for-tests"},
        )
        assert tok_res.status_code == 200
        headers = {"Authorization": f"Bearer {tok_res.json()['access_token']}"}

        # Feature engineering endpoint works with SQLAlchemy store active
        eng_res = client.post(
            "/api/v1/analysis/engineer",
            headers=headers,
            json={
                "dataset_id": "sample:customer_churn_sample.csv",
                "target_column": "churn",
                "numeric_transform_columns": ["monthly_spend"],
                "numeric_transform_method": "log1p",
            },
        )
        assert eng_res.status_code == 200
        assert eng_res.json()["summary"]["engineered_feature_count"] > 0

        # Multi-doc RAG endpoints
        up_rag = client.post(
            "/api/v1/ai/rag/documents",
            headers=headers,
            files=[
                ("files", ("doc1.txt", b"Annual recurring revenue increased by 24% in Q3.", "text/plain")),
                ("files", ("doc2.md", b"Customer churn dropped to 3.1% after onboarding redesign.", "text/markdown")),
            ],
            data={"collection_id": "qa_col"},
        )
        assert up_rag.status_code == 200
        assert up_rag.json()["total_documents"] == 2

        q_rag = client.post(
            "/api/v1/ai/rag/query",
            headers=headers,
            json={
                "question": "What happened to customer churn in Q3?",
                "collection_id": "qa_col",
                "min_score": 0.05,
                "provider": "openai",
                "enable_fallback": False,
            },
        )
        assert q_rag.status_code == 200
        assert len(q_rag.json()["sources"]) >= 1

        clr_rag = client.delete("/api/v1/ai/rag/documents?collection_id=qa_col", headers=headers)
        assert clr_rag.status_code == 200
    app.dependency_overrides.clear()

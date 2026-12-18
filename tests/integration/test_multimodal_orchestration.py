"""Integration tests for unified multimodal orchestration (Phase 7 & Phase 8)."""

import io
from pathlib import Path
import shutil

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from ai_modules.data_science import load_dataset
from ai_modules.multimodal_orchestrator import run_multimodal_pipeline
from backend.config.settings import Settings, get_settings
from backend.main import create_app


def _sample_png_bytes() -> bytes:
    img = Image.new("RGB", (128, 128), color=(60, 140, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


@pytest.fixture
def full_api_client(tmp_path: Path):
    datasets_dir = tmp_path / "datasets"
    models_dir = tmp_path / "models"
    (datasets_dir / "sample").mkdir(parents=True, exist_ok=True)
    shutil.copy(
        Path("datasets/sample/customer_churn_sample.csv"),
        datasets_dir / "sample" / "customer_churn_sample.csv",
    )
    shutil.copy(
        Path("datasets/sample/housing_metrics_sample.csv"),
        datasets_dir / "sample" / "housing_metrics_sample.csv",
    )

    test_settings = Settings(
        datasets_dir=datasets_dir,
        models_dir=models_dir,
        debug=True,
        openai_api_key="",
        huggingface_api_token="",
    )
    app = create_app(test_settings)
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_multimodal_orchestrator_bi_and_skipped_honesty(tmp_path: Path):
    df = load_dataset(Path("datasets/sample/customer_churn_sample.csv"))
    res = run_multimodal_pipeline(
        scenario="business_intelligence",
        context_goal="Customer churn & feedback review",
        df=df,
        dataset_name="customer_churn_sample.csv",
        ml_task_type="classification",
        ml_algorithm="random_forest",
        ml_target_column="churn",
        models_dir=tmp_path,
        text_input="Monthly subscribers reported delayed support tickets and billing confusion in Dallas.",
        use_transformer_nlp=False,
        image_bytes=None,
        genai_api_key="",
        generate_ai_narrative=True,
    )
    assert "data_science" in res["executed_modalities"]
    assert "machine_learning_training" in res["executed_modalities"]
    assert "nlp" in res["executed_modalities"]
    assert "decision_support" in res["executed_modalities"]
    skipped_mods = {s["module"] for s in res["skipped_modalities"]}
    assert "computer_vision" in skipped_mods
    assert "generative_ai_narrative" in skipped_mods


def test_multimodal_api_and_new_endpoints(full_api_client: TestClient):
    # Test ML suggest-task & compare
    suggest = full_api_client.get(
        "/api/v1/ml/suggest-task",
        params={"dataset_id": "sample:housing_metrics_sample.csv", "target_column": "property_price"},
    )
    assert suggest.status_code == 200
    assert suggest.json()["recommended_task"] == "regression"

    comp = full_api_client.post(
        "/api/v1/ml/compare",
        json={
            "dataset_id": "sample:housing_metrics_sample.csv",
            "task_type": "regression",
            "target_column": "property_price",
            "algorithms": ["linear_regression", "ridge"],
        },
    )
    assert comp.status_code == 200
    assert len(comp.json()["comparison"]) == 2

    # Test NLP upload-analyze (.txt)
    nlp_up = full_api_client.post(
        "/api/v1/ai/nlp/upload-analyze",
        files={"file": ("feedback.txt", b"Acme Corp saw strong Q3 growth in Boston.", "text/plain")},
        data={"task": "full", "use_transformer": "false"},
    )
    assert nlp_up.status_code == 200
    assert nlp_up.json()["ner"]["total_entities"] >= 1

    # Test GenAI assistant unconfigured honesty
    ai_res = full_api_client.post(
        "/api/v1/ai/genai/assistant",
        json={
            "query": "Explain dataset summary",
            "dataset_id": "sample:housing_metrics_sample.csv",
            "provider": "openai",
        },
    )
    assert ai_res.status_code == 200
    assert ai_res.json()["status"] == "api_key_required"
    assert ai_res.json()["grounded_context"]["dataset_context"]["rows"] == 24

    # Test Multimodal /analyze endpoint with CSV + text + image
    png = _sample_png_bytes()
    mm_res = full_api_client.post(
        "/api/v1/multimodal/analyze",
        data={
            "scenario": "financial_analysis",
            "context_goal": "Market and housing valuation check",
            "dataset_id": "sample:housing_metrics_sample.csv",
            "ml_task_type": "regression",
            "ml_target_column": "property_price",
            "text_input": "Market prices remained resilient in Boston during October.",
            "run_cv_detection": "true",
            "run_cv_segmentation": "false",
        },
        files={"image_file": ("property.png", png, "image/png")},
    )
    assert mm_res.status_code == 200, mm_res.text
    mm_json = mm_res.json()
    assert "data_science" in mm_json["executed_modalities"]
    assert "computer_vision_image" in mm_json["executed_modalities"]
    assert "decision_support" in mm_json["executed_modalities"]

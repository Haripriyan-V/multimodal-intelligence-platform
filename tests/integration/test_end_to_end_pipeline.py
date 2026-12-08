"""End-to-end integration tests across datasets, EDA, ML, Decision Support, and AI foundations."""

import io
from pathlib import Path
import shutil

from fastapi.testclient import TestClient
from PIL import Image
import pytest

from backend.config.settings import Settings, get_settings
from backend.main import create_app


@pytest.fixture
def integration_client(tmp_path: Path):
    datasets_dir = tmp_path / "datasets"
    models_dir = tmp_path / "models"
    (datasets_dir / "sample").mkdir(parents=True, exist_ok=True)
    shutil.copy(
        Path("datasets/sample/housing_metrics_sample.csv"),
        datasets_dir / "sample" / "housing_metrics_sample.csv",
    )

    test_settings = Settings(datasets_dir=datasets_dir, models_dir=models_dir, debug=True)
    app = create_app(test_settings)
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_full_regression_and_ai_foundations_integration(integration_client: TestClient):
    dataset_id = "sample:housing_metrics_sample.csv"

    # 1. EDA
    eda = integration_client.post(
        "/api/v1/analysis/eda",
        json={"dataset_id": dataset_id, "correlation_method": "pearson", "include_charts": True},
    )
    assert eda.status_code == 200
    assert eda.json()["overview"]["rows"] == 24

    # 2. Train regression model
    train = integration_client.post(
        "/api/v1/ml/train",
        json={
            "dataset_id": dataset_id,
            "task_type": "regression",
            "algorithm": "random_forest",
            "target_column": "property_price",
            "test_size": 0.25,
        },
    )
    assert train.status_code == 200
    model_id = train.json()["model_id"]

    # 3. Predict
    sample_record = {
        "area_sqft": 1900,
        "bedrooms": 3,
        "bathrooms": 2,
        "house_age_years": 7,
        "distance_city_km": 6.0,
        "neighborhood": "Midtown",
    }
    pred = integration_client.post(
        "/api/v1/ml/predict",
        json={"model_id": model_id, "records": [sample_record]},
    )
    assert pred.status_code == 200
    assert pred.json()["predictions"][0]["prediction"] > 0

    # 4. Decision support
    ds = integration_client.post(
        "/api/v1/decision-support/generate",
        json={
            "dataset_id": dataset_id,
            "model_id": model_id,
            "prediction_records": [sample_record],
            "context_goal": "Estimate property valuation",
        },
    )
    assert ds.status_code == 200
    assert len(ds.json()["recommendations"]) >= 1

    # 5. NLP endpoint
    nlp_res = integration_client.post(
        "/api/v1/ai/nlp/analyze",
        json={"text": "Strong location metrics and accurate pricing signal."},
    )
    assert nlp_res.status_code == 200
    assert nlp_res.json()["sentiment"]["label"] == "positive"

    # 6. Vision endpoint
    img = Image.new("RGB", (32, 32), color=(100, 150, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    vis_res = integration_client.post(
        "/api/v1/ai/vision/inspect",
        files={"file": ("sample.png", buf.getvalue(), "image/png")},
    )
    assert vis_res.status_code == 200
    assert vis_res.json()["status"] == "pretrained_model_required"

    # 7. GenAI capabilities & prompt preview
    cap_res = integration_client.get("/api/v1/ai/capabilities")
    assert cap_res.status_code == 200
    assert len(cap_res.json()["generative_ai"]["prompt_templates"]) == 3

    prompt_res = integration_client.post(
        "/api/v1/ai/genai/prompt-preview",
        json={
            "template_name": "dataset_insight_summary",
            "variables": {
                "dataset_name": "housing_metrics_sample.csv",
                "goal": "Price drivers",
                "eda_context": "24 rows, 7 columns",
            },
            "provider": "openai",
        },
    )
    assert prompt_res.status_code == 200
    assert "housing_metrics_sample.csv" in prompt_res.json()["rendered_prompt"]["user_prompt"]

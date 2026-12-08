"""API tests for the FastAPI backend (Phase 4)."""

from pathlib import Path
import shutil

from fastapi.testclient import TestClient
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
    res1 = api_client.get("/health")
    res2 = api_client.get("/api/v1/health")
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

    del_res = api_client.delete(f"/api/v1/datasets/{dataset_id}")
    assert del_res.status_code == 200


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

"""Comprehensive tests for Plant Disease Classification, Leaf Validation, Recommendations, and CV API Independence."""

import io
from pathlib import Path
import shutil

from fastapi.testclient import TestClient
import numpy as np
from PIL import Image, ImageFilter
import pytest

from ai_modules.computer_vision import (
    classify_plant_disease,
    get_disease_recommendations,
    get_supported_plant_classes,
)
from backend.config.settings import Settings, get_settings
from backend.main import create_app

FIXTURES_DIR = Path("tests/fixtures/vision")


@pytest.fixture
def vision_api_client(tmp_path: Path):
    datasets_dir = tmp_path / "datasets"
    models_dir = tmp_path / "models"
    (datasets_dir / "sample").mkdir(parents=True, exist_ok=True)
    shutil.copytree(Path("models/pretrained"), models_dir / "pretrained")

    test_settings = Settings(
        datasets_dir=datasets_dir,
        models_dir=models_dir,
        allowed_origins=["https://d1a1bx16kaw1db.cloudfront.net/"],
        app_env="production",
        debug=False,
    )
    app = create_app(test_settings)
    app.dependency_overrides[get_settings] = lambda: test_settings
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


@pytest.mark.parametrize(
    ("filename", "expected_species", "expected_disease", "expected_healthy"),
    [
        ("potato_healthy.jpg", "Potato", "Healthy", True),
        ("potato_early_blight.jpg", "Potato", "Early Blight", False),
        ("potato_late_blight.jpg", "Potato", "Late Blight", False),
        ("tomato_early_blight.jpg", "Tomato", "Early Blight", False),
        ("tomato_late_blight.jpg", "Tomato", "Late Blight", False),
        ("tomato_healthy.jpg", "Tomato", "Healthy", True),
        ("apple_scab.jpg", "Apple", "Apple Scab", False),
        ("corn_common_rust.jpg", "Corn (Maize)", "Common Rust", False),
    ],
)
def test_plant_disease_supported_crops_and_recommendations(
    filename: str, expected_species: str, expected_disease: str, expected_healthy: bool
):
    img_path = FIXTURES_DIR / filename
    res = classify_plant_disease(img_path, weights_dir=Path("models/pretrained"))
    assert res["status"] == "completed"
    assert res["is_plant_leaf"] is True
    assert res["plant_species"] == expected_species
    assert res["disease_name"] == expected_disease
    assert res["is_healthy"] is expected_healthy
    assert 0.60 <= res["confidence"] <= 1.0
    assert res["recommendations"] is not None
    assert len(res["recommendations"]["symptoms"]) >= 1
    assert len(res["recommendations"]["prevention_methods"]) >= 1
    assert len(res["recommendations"]["treatment_guidance"]) >= 1
    assert "Educational Guidance" in res["recommendations"]["disclaimer"]
    # Ensure no ImageNet labels appear in plant_disease predictions
    for pred in res["predictions"]:
        assert pred["plant_species"] in {c["plant_species"] for c in get_supported_plant_classes()}


@pytest.mark.parametrize("ood_name", ["ood_food.jpg", "ood_vehicle_or_animal_1.jpg", "ood_vehicle_or_animal_2.jpg"])
def test_unrelated_real_images_rejected_without_fabricated_disease(ood_name: str):
    res = classify_plant_disease(FIXTURES_DIR / ood_name, weights_dir=Path("models/pretrained"))
    assert res["status"] == "no_leaf_detected"
    assert res["is_plant_leaf"] is False
    assert res["message"] == "No supported plant leaf detected. Please upload a clear plant leaf image."
    assert res["recommendations"] is None
    assert res["disease_name"] is None


def test_synthetic_and_blank_images_rejected():
    # Solid green block without leaf structure
    solid = Image.new("RGB", (224, 224), color=(30, 150, 40))
    buf = io.BytesIO()
    solid.save(buf, format="PNG")
    res_solid = classify_plant_disease(buf.getvalue(), weights_dir=Path("models/pretrained"))
    assert res_solid["status"] == "no_leaf_detected"
    assert res_solid["recommendations"] is None

    # Synthetic geometric box
    arr = np.full((224, 224, 3), [50, 120, 210], dtype=np.uint8)
    arr[40:180, 40:180] = [230, 180, 40]
    buf2 = io.BytesIO()
    Image.fromarray(arr).save(buf2, format="PNG")
    res_box = classify_plant_disease(buf2.getvalue(), weights_dir=Path("models/pretrained"))
    assert res_box["status"] == "no_leaf_detected"
    assert res_box["recommendations"] is None


def test_blurry_and_low_confidence_safeguards():
    # Heavily blur tomato_early_blight to trigger quality warning and/or uncertain safeguard
    img = Image.open(FIXTURES_DIR / "tomato_early_blight.jpg").convert("RGB")
    blurry = img.filter(ImageFilter.GaussianBlur(radius=6.0))
    buf = io.BytesIO()
    blurry.save(buf, format="PNG")

    res = classify_plant_disease(buf.getvalue(), weights_dir=Path("models/pretrained"))
    assert res["leaf_validation"]["image_quality"]["is_blurry"] is True
    assert len(res["leaf_validation"]["quality_warnings"]) >= 1
    if res["status"] == "uncertain":
        assert res["recommendations"] is None

    # Strict high confidence threshold must withhold recommendations when unmet
    res_strict = classify_plant_disease(
        FIXTURES_DIR / "tomato_early_blight.jpg",
        confidence_threshold=0.98,
        weights_dir=Path("models/pretrained"),
    )
    assert res_strict["status"] == "uncertain"
    assert res_strict["recommendations"] is None


def test_recommendation_engine_distinct_guidance_and_no_chemical_dosages():
    eb = get_disease_recommendations("Potato", "Early Blight", is_healthy=False)
    lb = get_disease_recommendations("Potato", "Late Blight", is_healthy=False)
    hl = get_disease_recommendations("Potato", "Healthy", is_healthy=True)
    assert eb["symptoms"] != lb["symptoms"]
    assert eb["treatment_guidance"] != hl["treatment_guidance"]
    for rec in (eb, lb, hl):
        combined = " ".join(rec["treatment_guidance"]).lower()
        assert "ml/l" not in combined and "grams per" not in combined


def test_cv_api_plant_disease_cors_and_task_independence(vision_api_client: TestClient, monkeypatch):
    # Verify CORS origin trailing slash normalization works for CloudFront origin
    preflight = vision_api_client.options(
        "/api/v1/ai/vision/image",
        headers={
            "Origin": "https://d1a1bx16kaw1db.cloudfront.net",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert preflight.status_code == 200
    assert (
        preflight.headers.get("access-control-allow-origin")
        == "https://d1a1bx16kaw1db.cloudfront.net"
    )

    # Mock YOLO object detection to crash; plant_disease and processing must still succeed
    def _yolo_boom(*args, **kwargs):
        raise RuntimeError("Simulated YOLO runtime crash")

    monkeypatch.setattr("backend.services.ai_modules_service.detect_objects_yolo", _yolo_boom)

    leaf_bytes = (FIXTURES_DIR / "potato_early_blight.jpg").read_bytes()
    res = vision_api_client.post(
        "/api/v1/ai/vision/image",
        data={"task": "full", "operation": "denoise", "top_k": "5"},
        files={"file": ("potato.jpg", leaf_bytes, "image/jpeg")},
    )
    assert res.status_code == 200, res.text
    payload = res.json()
    assert payload["processing"]["operation"] == "denoise"
    assert payload["plant_disease"]["status"] == "completed"
    assert payload["plant_disease"]["plant_species"] == "Potato"
    assert payload["plant_disease"]["disease_name"] == "Early Blight"
    assert payload["object_detection"]["status"] == "error"
    assert "object_detection" in payload["task_errors"]

    # Invalid file extension returns 400
    bad_ext = vision_api_client.post(
        "/api/v1/ai/vision/image",
        data={"task": "plant_disease"},
        files={"file": ("bad.txt", b"hello", "text/plain")},
    )
    assert bad_ext.status_code == 400

    # Empty payload returns 400
    empty_res = vision_api_client.post(
        "/api/v1/ai/vision/image",
        data={"task": "plant_disease"},
        files={"file": ("empty.jpg", b"", "image/jpeg")},
    )
    assert empty_res.status_code == 400

"""Unit and compatibility tests for local and mocked AWS S3 dataset storage."""

from __future__ import annotations

import asyncio
from io import BytesIO
from pathlib import Path
import shutil
from typing import Any, Dict

from botocore.exceptions import ClientError, EndpointConnectionError, NoCredentialsError
from fastapi import UploadFile
from fastapi.testclient import TestClient
import pytest

from backend.config.settings import Settings, get_settings
from backend.database.metadata_store import MetadataStore
from backend.main import create_app
from backend.services.ai_modules_service import AIModulesService
from backend.services.analysis_service import AnalysisService
from backend.services.dataset_service import DatasetService
from backend.services.decision_service import DecisionService
from backend.services.ml_service import MLService
from backend.services.multimodal_service import MultimodalService
from backend.storage import (
    DatasetStorageError,
    LocalDatasetStorage,
    S3DatasetStorage,
    get_dataset_storage,
)
from backend.utils.file_manager import parse_dataset_id, sanitize_filename


class FakeS3Client:
    """In-memory fake boto3 S3 client for offline unit testing (never hits AWS)."""

    def __init__(self, expected_bucket: str):
        self.expected_bucket = expected_bucket
        self.objects: Dict[str, bytes] = {}
        self.put_calls: list[dict[str, Any]] = []
        self.download_calls: list[str] = []
        self.delete_calls: list[str] = []
        self.forced_error: Exception | None = None

    def _maybe_raise(self) -> None:
        if self.forced_error is not None:
            raise self.forced_error

    @staticmethod
    def _not_found(key: str) -> ClientError:
        return ClientError(
            {"Error": {"Code": "NoSuchKey", "Message": f"Key {key} not found"}, "ResponseMetadata": {"HTTPStatusCode": 404}},
            "GetObject",
        )

    def put_object(self, Bucket: str, Key: str, Body: bytes, **kwargs) -> Dict[str, Any]:
        self._maybe_raise()
        assert Bucket == self.expected_bucket
        self.objects[Key] = bytes(Body)
        self.put_calls.append({"Bucket": Bucket, "Key": Key, "Extra": kwargs})
        return {"ETag": f'"etag-{len(Body)}"'}

    def head_object(self, Bucket: str, Key: str) -> Dict[str, Any]:
        self._maybe_raise()
        assert Bucket == self.expected_bucket
        if Key not in self.objects:
            raise self._not_found(Key)
        return {"ContentLength": len(self.objects[Key]), "ETag": f'"etag-{len(self.objects[Key])}"'}

    def download_file(self, Bucket: str, Key: str, Filename: str) -> None:
        self._maybe_raise()
        assert Bucket == self.expected_bucket
        self.download_calls.append(Key)
        if Key not in self.objects:
            raise self._not_found(Key)
        Path(Filename).write_bytes(self.objects[Key])

    def delete_object(self, Bucket: str, Key: str) -> Dict[str, Any]:
        self._maybe_raise()
        assert Bucket == self.expected_bucket
        self.delete_calls.append(Key)
        self.objects.pop(Key, None)
        return {"DeleteMarker": True}


def _make_settings(
    tmp_path: Path,
    backend: str = "local",
    bucket: str = "mip-data-dev-494452560450-ap-south-1",
    region: str = "ap-south-1",
) -> Settings:
    datasets_dir = tmp_path / "datasets"
    models_dir = tmp_path / "models"
    (datasets_dir / "sample").mkdir(parents=True, exist_ok=True)
    sample_src = Path("datasets/sample/customer_churn_sample.csv")
    if sample_src.exists():
        shutil.copy(sample_src, datasets_dir / "sample" / "customer_churn_sample.csv")

    return Settings(
        datasets_dir=datasets_dir,
        models_dir=models_dir,
        dataset_storage_backend=backend,
        aws_s3_bucket_name=bucket if backend == "s3" else "",
        aws_region=region,
        openai_api_key="",
        gemini_api_key="",
        groq_api_key="",
        openrouter_api_key="",
        huggingface_api_token="",
        debug=True,
    )


def _sample_csv_bytes() -> bytes:
    rows = ["age,tenure_months,monthly_spend,support_tickets,contract_type,region,churn"]
    for i in range(1, 21):
        churn = 1 if i % 2 == 0 else 0
        contract = "Month-to-Month" if churn else "Annual"
        region = "South" if i % 3 == 0 else "North"
        rows.append(f"{22 + i},{2 + i},{40.5 + i},{i % 5},{contract},{region},{churn}")
    return ("\n".join(rows) + "\n").encode("utf-8")


# ---------------------------------------------------------------------------
# Configuration & path safety
# ---------------------------------------------------------------------------

def test_settings_storage_validation(tmp_path: Path):
    local_cfg = _make_settings(tmp_path, backend="local")
    assert local_cfg.dataset_storage_backend == "local"
    assert isinstance(get_dataset_storage(local_cfg), LocalDatasetStorage)

    with pytest.raises(ValueError, match="AWS_S3_BUCKET_NAME"):
        Settings(
            datasets_dir=tmp_path / "d",
            models_dir=tmp_path / "m",
            dataset_storage_backend="s3",
            aws_s3_bucket_name="",
        )

    with pytest.raises(ValueError, match="Invalid DATASET_STORAGE_BACKEND"):
        Settings(
            datasets_dir=tmp_path / "d2",
            models_dir=tmp_path / "m2",
            dataset_storage_backend="unknown_backend",
        )


def test_filename_sanitization_and_dataset_id_traversal():
    assert sanitize_filename("sales report (2026).csv") == "sales_report_2026_.csv"
    assert parse_dataset_id("raw:sales_2026.csv") == ("raw", "sales_2026.csv")

    for bad_name in ("", ".", "..", "...", "\x00bad.csv"):
        with pytest.raises(ValueError):
            sanitize_filename(bad_name)

    for bad_id in ("", "../secret.csv", "raw:../secret.csv", "raw:a/b.csv", "evil:file.csv", "raw:bad name.csv"):
        with pytest.raises(ValueError):
            parse_dataset_id(bad_id)


# ---------------------------------------------------------------------------
# Local storage backend
# ---------------------------------------------------------------------------

def test_local_storage_crud(tmp_path: Path):
    settings = _make_settings(tmp_path, backend="local")
    storage = LocalDatasetStorage(settings)
    store = MetadataStore(settings.datasets_dir / "metadata_registry.json")

    artifact = storage.save_bytes("raw", "local_test.csv", b"a,b\n1,2\n")
    assert artifact.dataset_id == "raw:local_test.csv"
    assert artifact.local_path.exists()
    assert storage.exists("raw:local_test.csv")

    resolved = storage.ensure_local_path("raw:local_test.csv")
    assert resolved == artifact.local_path

    listed_ids = {item["dataset_id"] for item in storage.list_datasets(store)}
    assert "raw:local_test.csv" in listed_ids
    assert "sample:customer_churn_sample.csv" in listed_ids

    with pytest.raises(ValueError, match="sample"):
        storage.delete("sample:customer_churn_sample.csv")

    storage.delete("raw:local_test.csv")
    assert not storage.exists("raw:local_test.csv")


# ---------------------------------------------------------------------------
# S3 storage backend + caching + error handling
# ---------------------------------------------------------------------------

def test_s3_storage_upload_cache_reuse_and_delete(tmp_path: Path):
    settings = _make_settings(tmp_path, backend="s3")
    fake_s3 = FakeS3Client(expected_bucket=settings.aws_s3_bucket_name)
    storage = S3DatasetStorage(settings, s3_client=fake_s3)

    payload = b"col1,col2\n10,20\n30,40\n"
    artifact = storage.save_bytes("raw", "upload_1.csv", payload)
    assert artifact.s3_key == "datasets/raw/upload_1.csv"
    assert fake_s3.objects["datasets/raw/upload_1.csv"] == payload
    assert fake_s3.put_calls[0]["Extra"]["ServerSideEncryption"] == "AES256"
    assert artifact.local_path.exists()

    # Cache hit on existing file must not invoke S3 download_file
    path1 = storage.ensure_local_path("raw:upload_1.csv", record={"category": "raw", "filename": "upload_1.csv", "s3_key": "datasets/raw/upload_1.csv", "size_bytes": len(payload)})
    assert path1 == artifact.local_path
    assert len(fake_s3.download_calls) == 0

    # Remove cache -> cache miss triggers exactly 1 download; second call hits cache
    artifact.local_path.unlink()
    path2 = storage.ensure_local_path("raw:upload_1.csv")
    path3 = storage.ensure_local_path("raw:upload_1.csv")
    assert path2.read_bytes() == payload
    assert path2 == path3
    assert fake_s3.download_calls == ["datasets/raw/upload_1.csv"]

    # Stale/corrupted cache size mismatch triggers clean re-download
    artifact.local_path.write_bytes(b"corrupt")
    path4 = storage.ensure_local_path(
        "raw:upload_1.csv",
        record={"category": "raw", "filename": "upload_1.csv", "s3_key": "datasets/raw/upload_1.csv", "size_bytes": len(payload)},
    )
    assert path4.read_bytes() == payload
    assert len(fake_s3.download_calls) == 2

    # Sample datasets always resolve locally without touching S3
    sample_path = storage.ensure_local_path("sample:customer_churn_sample.csv")
    assert sample_path.exists()
    assert len(fake_s3.download_calls) == 2

    # Delete removes S3 object and cache file
    storage.delete("raw:upload_1.csv")
    assert "datasets/raw/upload_1.csv" not in fake_s3.objects
    assert not artifact.local_path.exists()


def test_s3_storage_error_translation_and_key_safety(tmp_path: Path):
    settings = _make_settings(tmp_path, backend="s3")
    fake_s3 = FakeS3Client(expected_bucket=settings.aws_s3_bucket_name)
    storage = S3DatasetStorage(settings, s3_client=fake_s3)

    # Untrusted tampered key in metadata is rejected
    with pytest.raises(ValueError, match="untrusted S3 object key"):
        storage.ensure_local_path(
            "raw:file.csv",
            record={"category": "raw", "filename": "file.csv", "s3_key": "secrets/other.csv"},
        )

    # Missing object -> FileNotFoundError
    with pytest.raises(FileNotFoundError):
        storage.ensure_local_path("raw:missing_file.csv")

    # Permission error (403 AccessDenied) -> DatasetStorageError without bucket leak
    fake_s3.forced_error = ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "Access Denied"}, "ResponseMetadata": {"HTTPStatusCode": 403}},
        "PutObject",
    )
    with pytest.raises(DatasetStorageError, match="Access denied"):
        storage.save_bytes("raw", "denied.csv", b"a,b\n1,2\n")

    # Network error -> DatasetStorageError
    fake_s3.forced_error = EndpointConnectionError(endpoint_url="https://s3.ap-south-1.amazonaws.com")
    with pytest.raises(DatasetStorageError, match="unreachable"):
        storage.ensure_local_path("raw:net_err.csv")

    # Incomplete / 0-byte download must not leave partial cache artifacts
    fake_s3.forced_error = None
    fake_s3.objects["datasets/raw/empty_dl.csv"] = b""
    with pytest.raises(DatasetStorageError, match="empty dataset"):
        storage.ensure_local_path("raw:empty_dl.csv")
    cache_raw_dir = settings.dataset_cache_dir / "raw"
    assert not (cache_raw_dir / "empty_dl.csv").exists()
    assert list(cache_raw_dir.glob(".tmp_*")) == []

    # Missing credentials -> DatasetStorageError
    fake_s3.forced_error = NoCredentialsError()
    with pytest.raises(DatasetStorageError, match="credentials"):
        storage.ensure_local_path("raw:no_creds.csv")


# ---------------------------------------------------------------------------
# DatasetService & FastAPI endpoints in local vs mocked S3 mode
# ---------------------------------------------------------------------------

def test_dataset_service_local_and_s3_crud_via_api(tmp_path: Path, monkeypatch):
    # Local mode quick check
    local_settings = _make_settings(tmp_path / "local", backend="local")
    local_svc = DatasetService(local_settings)
    local_upload = UploadFile(file=BytesIO(b"x,y\n1,2\n3,4\n"), filename="local.csv")
    local_res = asyncio.run(local_svc.save_upload(local_upload))
    assert local_res["dataset_id"].startswith("raw:local_")
    assert (local_settings.datasets_dir / "raw" / local_res["filename"]).exists()

    # S3 mode end-to-end API CRUD with mocked boto3 client
    s3_settings = _make_settings(tmp_path / "s3", backend="s3")
    fake_s3 = FakeS3Client(expected_bucket=s3_settings.aws_s3_bucket_name)
    monkeypatch.setattr("boto3.client", lambda service_name, **kwargs: fake_s3)

    app = create_app(s3_settings)
    app.dependency_overrides[get_settings] = lambda: s3_settings
    csv_payload = _sample_csv_bytes()

    with TestClient(app) as client:
        # Invalid CSV is rejected before hitting S3
        bad_up = client.post(
            "/api/v1/datasets/upload",
            files={"file": ("broken.csv", b"", "text/csv")},
        )
        assert bad_up.status_code == 400
        assert len(fake_s3.objects) == 0

        up = client.post(
            "/api/v1/datasets/upload",
            files={"file": ("s3_churn.csv", csv_payload, "text/csv")},
        )
        assert up.status_code == 200
        body = up.json()
        ds_id = body["dataset_id"]
        assert body["rows"] == 20

        # Ensure nothing written into local raw/ storage; stored in S3 + cache
        raw_local_files = [p for p in (s3_settings.datasets_dir / "raw").iterdir() if p.is_file()]
        assert raw_local_files == []
        assert len(fake_s3.objects) == 1

        # Listing comes from metadata + sample
        listed = client.get("/api/v1/datasets")
        assert listed.status_code == 200
        listed_ids = {item["dataset_id"] for item in listed.json()["datasets"]}
        assert ds_id in listed_ids
        assert "sample:customer_churn_sample.csv" in listed_ids

        # Purge local cache to prove preview and download re-fetch from S3
        cache_file = s3_settings.dataset_cache_dir / "raw" / body["filename"]
        assert cache_file.exists()
        cache_file.unlink()

        preview = client.get(f"/api/v1/datasets/{ds_id}/preview")
        assert preview.status_code == 200
        assert preview.json()["rows"] == 20
        assert cache_file.exists()

        dl = client.get(f"/api/v1/datasets/{ds_id}/download")
        assert dl.status_code == 200
        assert b"age,tenure_months,monthly_spend" in dl.content

        # Delete removes S3 object, cache, and metadata record
        deleted = client.delete(f"/api/v1/datasets/{ds_id}")
        assert deleted.status_code == 200
        assert fake_s3.objects == {}
        assert not cache_file.exists()
        assert client.get(f"/api/v1/datasets/{ds_id}/preview").status_code == 404

        # S3 credential failure returns 503 safely without leaking secrets
        fake_s3.forced_error = NoCredentialsError()
        err_up = client.post(
            "/api/v1/datasets/upload",
            files={"file": ("fail.csv", csv_payload, "text/csv")},
        )
        assert err_up.status_code == 503
        assert "credentials" in err_up.json()["detail"].lower()

    app.dependency_overrides.clear()


# ---------------------------------------------------------------------------
# Downstream AI/ML services compatibility in S3 mode
# ---------------------------------------------------------------------------

def test_downstream_services_compatibility_in_s3_mode(tmp_path: Path, monkeypatch):
    s3_settings = _make_settings(tmp_path, backend="s3")
    fake_s3 = FakeS3Client(expected_bucket=s3_settings.aws_s3_bucket_name)
    monkeypatch.setattr("boto3.client", lambda service_name, **kwargs: fake_s3)

    ds_svc = DatasetService(s3_settings)
    upload = UploadFile(file=BytesIO(_sample_csv_bytes()), filename="pipeline_churn.csv")
    uploaded = asyncio.run(ds_svc.save_upload(upload))
    raw_id = uploaded["dataset_id"]

    # Purge local cache before downstream analysis to force S3 download -> Pandas path
    (s3_settings.dataset_cache_dir / "raw" / uploaded["filename"]).unlink()

    analysis_svc = AnalysisService(s3_settings)
    eda = analysis_svc.run_exploratory_analysis(raw_id, include_charts=False)
    assert eda["overview"]["rows"] == 20

    cleaned = analysis_svc.clean_and_save_dataset(raw_id)
    cleaned_id = cleaned["cleaned_dataset_id"]
    assert cleaned_id.startswith("processed:")
    cleaned_name = cleaned_id.split(":", 1)[1]
    assert f"datasets/processed/{cleaned_name}" in fake_s3.objects

    # Purge processed cache before ML training to confirm S3 processed download works
    (s3_settings.dataset_cache_dir / "processed" / cleaned_name).unlink()

    ml_svc = MLService(s3_settings)
    trained = ml_svc.train(
        dataset_id=cleaned_id,
        task_type="classification",
        algorithm="logistic_regression",
        target_column="churn",
        test_size=0.2,
    )
    model_id = trained["model_id"]
    pred = ml_svc.predict(
        model_id=model_id,
        records=[
            {
                "age": 30,
                "tenure_months": 10,
                "monthly_spend": 55.0,
                "support_tickets": 2,
                "contract_type": "Month-to-Month",
                "region": "North",
            }
        ],
    )
    assert pred["count"] == 1

    decision_svc = DecisionService(s3_settings)
    report = decision_svc.generate_report(dataset_id=cleaned_id, model_id=model_id)
    assert report["overall_risk_level"] in {"low", "medium", "high"}

    multimodal_svc = MultimodalService(s3_settings)
    mm_res = asyncio.run(
        multimodal_svc.execute_workflow(
            scenario="business_intelligence",
            dataset_id=cleaned_id,
            ml_task_type="classification",
            ml_target_column="churn",
            text_input="Enterprise support improved across northern accounts.",
            generate_ai_narrative=False,
        )
    )
    assert "data_science" in mm_res["executed_modalities"]
    assert "machine_learning_training" in mm_res["executed_modalities"]

    ai_svc = AIModulesService(s3_settings)
    gai = ai_svc.run_genai_assistant(
        query="Summarize the churn dataset features",
        provider="openai",
        dataset_id=cleaned_id,
    )
    assert gai["status"] == "api_key_required"
    assert "dataset_context" in gai["grounded_context"]
    assert gai["grounded_context"]["dataset_context"]["rows"] == 20

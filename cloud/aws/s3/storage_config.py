"""AWS S3 storage adapter blueprint for datasets and serialized ML models."""

from __future__ import annotations

from pathlib import Path
from typing import Dict


class S3ArtifactLayout:
    """Standardized S3 key prefixes matching local platform directories."""

    RAW_DATASETS_PREFIX = "datasets/raw/"
    PROCESSED_DATASETS_PREFIX = "datasets/processed/"
    TRAINED_MODELS_PREFIX = "models/trained/"
    MODEL_CONFIGS_PREFIX = "models/model_configs/"

    @classmethod
    def dataset_key(cls, filename: str, processed: bool = False) -> str:
        prefix = cls.PROCESSED_DATASETS_PREFIX if processed else cls.RAW_DATASETS_PREFIX
        return f"{prefix}{Path(filename).name}"

    @classmethod
    def model_artifact_key(cls, model_id: str) -> str:
        return f"{cls.TRAINED_MODELS_PREFIX}{model_id}.joblib"

    @classmethod
    def model_config_key(cls, model_id: str) -> str:
        return f"{cls.MODEL_CONFIGS_PREFIX}{model_id}.json"


class S3StorageClient:
    """Lazy boto3 S3 wrapper for future cloud storage integration (no network call on init)."""

    def __init__(self, bucket_name: str, region: str = "us-east-1"):
        self.bucket_name = bucket_name
        self.region = region
        self._client = None

    def _get_client(self):
        if self._client is None:
            try:
                import boto3  # type: ignore
            except ImportError as exc:
                raise RuntimeError(
                    "boto3 is required for S3 operations. Install boto3 and configure IAM credentials."
                ) from exc
            self._client = boto3.client("s3", region_name=self.region)
        return self._client

    def upload_file(self, local_path: Path, s3_key: str) -> Dict[str, str]:
        client = self._get_client()
        client.upload_file(
            str(local_path),
            self.bucket_name,
            s3_key,
            ExtraArgs={"ServerSideEncryption": "AES256"},
        )
        return {"bucket": self.bucket_name, "key": s3_key, "uri": f"s3://{self.bucket_name}/{s3_key}"}

    def download_file(self, s3_key: str, destination_path: Path) -> Path:
        destination_path.parent.mkdir(parents=True, exist_ok=True)
        client = self._get_client()
        client.download_file(self.bucket_name, s3_key, str(destination_path))
        return destination_path

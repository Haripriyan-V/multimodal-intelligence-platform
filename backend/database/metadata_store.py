"""Metadata persistence abstraction supporting JSON storage and SQLAlchemy (PostgreSQL/SQLite)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
import logging
from pathlib import Path
from typing import TYPE_CHECKING, Any, Dict, List, Optional

if TYPE_CHECKING:
    from backend.config.settings import Settings

logger = logging.getLogger("multimodal_platform.database")


class MetadataStore:
    """Persist dataset and analysis metadata locally without requiring an external DB server."""

    def __init__(self, store_path: Path):
        self.store_path = Path(store_path)
        self.store_path.parent.mkdir(parents=True, exist_ok=True)

    def _read(self) -> Dict[str, Any]:
        if not self.store_path.exists():
            return {"datasets": {}, "eda_runs": {}, "decision_reports": []}
        try:
            return json.loads(self.store_path.read_text(encoding="utf-8"))
        except Exception:
            return {"datasets": {}, "eda_runs": {}, "decision_reports": []}

    def _write(self, data: Dict[str, Any]) -> None:
        self.store_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def save_dataset_record(self, dataset_id: str, record: Dict[str, Any]) -> None:
        data = self._read()
        data["datasets"][dataset_id] = record
        self._write(data)

    def get_dataset_record(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        return self._read()["datasets"].get(dataset_id)

    def list_dataset_records(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        records = list(self._read().get("datasets", {}).values())
        if category:
            records = [r for r in records if r.get("category") == category]
        records.sort(
            key=lambda r: str(r.get("uploaded_at") or r.get("created_at") or ""),
            reverse=True,
        )
        return records

    def delete_dataset_record(self, dataset_id: str) -> bool:
        data = self._read()
        if dataset_id in data["datasets"]:
            del data["datasets"][dataset_id]
            data["eda_runs"].pop(dataset_id, None)
            self._write(data)
            return True
        return False

    def save_eda_run(self, dataset_id: str, eda_summary: Dict[str, Any]) -> None:
        data = self._read()
        data["eda_runs"][dataset_id] = {
            "updated_at": datetime.now(timezone.utc).isoformat(),
            "summary": eda_summary,
        }
        self._write(data)

    def get_eda_run(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        entry = self._read()["eda_runs"].get(dataset_id)
        return entry["summary"] if entry else None

    def save_decision_report(self, report: Dict[str, Any]) -> None:
        data = self._read()
        reports: List[Dict[str, Any]] = data.setdefault("decision_reports", [])
        reports.insert(0, report)
        data["decision_reports"] = reports[:25]
        self._write(data)

    def list_decision_reports(self) -> List[Dict[str, Any]]:
        return self._read().get("decision_reports", [])


def get_metadata_store(settings: "Settings"):
    """Return configured MetadataStore (JSON default, or SQLAlchemy PostgreSQL/SQLite when enabled)."""
    backend = (getattr(settings, "storage_backend", "json") or "json").strip().lower()
    if backend in {"database", "postgres", "postgresql", "sqlite", "sqlalchemy"}:
        from backend.database.sql_store import SqlMetadataStore

        db_url = (getattr(settings, "database_url", "") or "").strip()
        if not db_url:
            db_url = f"sqlite:///{(settings.datasets_dir / 'platform_metadata.db').as_posix()}"
        try:
            return SqlMetadataStore(db_url)
        except Exception as exc:
            logger.warning("SQL metadata store initialization failed (%s); falling back to JSON store.", exc)

    return MetadataStore(settings.datasets_dir / "metadata_registry.json")

"""SQLAlchemy persistence backend supporting PostgreSQL and SQLite."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from typing import Any, Dict, List, Optional

from sqlalchemy import DateTime, Integer, String, Text, create_engine, select
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


class DatasetMetadataRow(Base):
    __tablename__ = "datasets_meta"

    dataset_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    filename: Mapped[str] = mapped_column(String(255), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class EdaRunRow(Base):
    __tablename__ = "eda_runs"

    dataset_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    summary_json: Mapped[str] = mapped_column(Text, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class DecisionReportRow(Base):
    __tablename__ = "decision_reports"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    dataset_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    overall_risk_level: Mapped[str] = mapped_column(String(32), nullable=False, default="low")
    report_json: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )


class SqlMetadataStore:
    """SQLAlchemy-backed metadata store compatible with PostgreSQL and SQLite."""

    def __init__(self, database_url: str):
        self.database_url = database_url
        connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
        self.engine = create_engine(database_url, future=True, pool_pre_ping=True, connect_args=connect_args)
        Base.metadata.create_all(self.engine)
        self._session_factory = sessionmaker(bind=self.engine, expire_on_commit=False, class_=Session)

    def save_dataset_record(self, dataset_id: str, record: Dict[str, Any]) -> None:
        now = datetime.now(timezone.utc)
        payload = json.dumps(record)
        with self._session_factory() as session:
            existing = session.get(DatasetMetadataRow, dataset_id)
            if existing:
                existing.filename = str(record.get("filename", dataset_id))
                existing.category = str(record.get("category", "raw"))
                existing.payload_json = payload
                existing.updated_at = now
            else:
                session.add(
                    DatasetMetadataRow(
                        dataset_id=dataset_id,
                        filename=str(record.get("filename", dataset_id)),
                        category=str(record.get("category", "raw")),
                        payload_json=payload,
                        updated_at=now,
                    )
                )
            session.commit()

    def get_dataset_record(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        with self._session_factory() as session:
            row = session.get(DatasetMetadataRow, dataset_id)
            return json.loads(row.payload_json) if row else None

    def list_dataset_records(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._session_factory() as session:
            stmt = select(DatasetMetadataRow).order_by(DatasetMetadataRow.updated_at.desc())
            if category:
                stmt = stmt.where(DatasetMetadataRow.category == category)
            rows = session.scalars(stmt).all()
            return [json.loads(r.payload_json) for r in rows]

    def delete_dataset_record(self, dataset_id: str) -> bool:
        with self._session_factory() as session:
            row = session.get(DatasetMetadataRow, dataset_id)
            if not row:
                return False
            session.delete(row)
            eda_row = session.get(EdaRunRow, dataset_id)
            if eda_row:
                session.delete(eda_row)
            session.commit()
            return True

    def save_eda_run(self, dataset_id: str, eda_summary: Dict[str, Any]) -> None:
        now = datetime.now(timezone.utc)
        payload = json.dumps(eda_summary)
        with self._session_factory() as session:
            existing = session.get(EdaRunRow, dataset_id)
            if existing:
                existing.summary_json = payload
                existing.updated_at = now
            else:
                session.add(EdaRunRow(dataset_id=dataset_id, summary_json=payload, updated_at=now))
            session.commit()

    def get_eda_run(self, dataset_id: str) -> Optional[Dict[str, Any]]:
        with self._session_factory() as session:
            row = session.get(EdaRunRow, dataset_id)
            return json.loads(row.summary_json) if row else None

    def save_decision_report(self, report: Dict[str, Any]) -> None:
        payload = json.dumps(report)
        with self._session_factory() as session:
            session.add(
                DecisionReportRow(
                    dataset_name=report.get("dataset_name"),
                    overall_risk_level=str(report.get("overall_risk_level", "low")),
                    report_json=payload,
                )
            )
            session.commit()

    def list_decision_reports(self, limit: int = 25) -> List[Dict[str, Any]]:
        with self._session_factory() as session:
            stmt = select(DecisionReportRow).order_by(DecisionReportRow.id.desc()).limit(limit)
            rows = session.scalars(stmt).all()
            return [json.loads(r.report_json) for r in rows]

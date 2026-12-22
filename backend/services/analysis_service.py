"""Data cleaning, EDA, and chart rendering service."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from ai_modules.data_science.data_cleaning.cleaner import clean_dataset
from ai_modules.data_science.data_collection.loader import dataframe_to_records, load_dataset
from ai_modules.data_science.exploratory_data_analysis.eda import run_eda
from ai_modules.data_science.feature_engineering.engineer import (
    engineer_features,
    transform_numeric_columns,
)
from ai_modules.data_science.visualization.charts import (
    build_eda_chart_bundle,
    render_matplotlib_chart,
)
from backend.config.settings import Settings
from backend.database.metadata_store import get_metadata_store
from backend.storage import get_dataset_storage, resolve_dataset_local_path


class AnalysisService:
    """Coordinate data cleaning, exploratory data analysis, and visualizations."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()
        self.store = get_metadata_store(self.settings)
        self.storage = get_dataset_storage(self.settings)

    def run_exploratory_analysis(
        self,
        dataset_id: str,
        correlation_method: str = "pearson",
        include_charts: bool = True,
    ) -> Dict[str, Any]:
        path = resolve_dataset_local_path(self.settings, dataset_id, store=self.store)
        df = load_dataset(path)
        eda_result = run_eda(df, correlation_method=correlation_method)
        charts = build_eda_chart_bundle(df) if include_charts else None

        self.store.save_eda_run(dataset_id, eda_result)
        return {
            "dataset_id": dataset_id,
            **eda_result,
            "charts": charts,
        }

    def clean_and_save_dataset(
        self,
        dataset_id: str,
        drop_duplicates: bool = True,
        missing_strategy: str = "auto",
        type_map: Optional[Dict[str, str]] = None,
        outlier_strategy: Optional[str] = None,
        fill_value: Any = None,
    ) -> Dict[str, Any]:
        path = resolve_dataset_local_path(self.settings, dataset_id, store=self.store)
        df = load_dataset(path)
        cleaned_df, report = clean_dataset(
            df,
            drop_duplicates=drop_duplicates,
            missing_strategy=missing_strategy,
            type_map=type_map,
            outlier_strategy=outlier_strategy,
            fill_value=fill_value,
        )

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        out_name = f"{path.stem}_cleaned_{timestamp}.csv"
        csv_bytes = cleaned_df.to_csv(index=False).encode("utf-8")
        artifact = self.storage.save_bytes("processed", out_name, csv_bytes)

        cleaned_id = artifact.dataset_id
        record: Dict[str, Any] = {
            "dataset_id": cleaned_id,
            "filename": artifact.filename,
            "source_dataset_id": dataset_id,
            "category": artifact.category,
            "size_bytes": artifact.size_bytes,
            "extension": artifact.extension,
            "storage_backend": artifact.storage_backend,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "rows": int(cleaned_df.shape[0]),
            "columns": int(cleaned_df.shape[1]),
        }
        if artifact.s3_key:
            record["s3_key"] = artifact.s3_key
        if artifact.etag:
            record["etag"] = artifact.etag
        self.store.save_dataset_record(cleaned_id, record)

        return {
            "source_dataset_id": dataset_id,
            "cleaned_dataset_id": cleaned_id,
            "report": report,
            "preview": dataframe_to_records(cleaned_df, max_rows=10),
        }

    def engineer_dataset_features(
        self,
        dataset_id: str,
        target_column: Optional[str] = None,
        scaling: str = "standard",
        encoding: str = "onehot",
        extract_dates: bool = True,
        numeric_transform_columns: Optional[list[str]] = None,
        numeric_transform_method: str = "log1p",
    ) -> Dict[str, Any]:
        path = resolve_dataset_local_path(self.settings, dataset_id, store=self.store)
        df = load_dataset(path)
        transform_report = None
        working = df
        if numeric_transform_columns:
            working, transform_report = transform_numeric_columns(
                working,
                columns=numeric_transform_columns,
                method=numeric_transform_method,
            )
        engineered_df, feature_names, _, summary = engineer_features(
            working,
            target_column=target_column,
            scaling=scaling,
            encoding=encoding,
            extract_dates=extract_dates,
        )
        return {
            "dataset_id": dataset_id,
            "summary": summary,
            "numeric_transforms": transform_report,
            "engineered_feature_names": feature_names[:60],
            "preview": dataframe_to_records(engineered_df, max_rows=10),
        }

    def render_chart(
        self,
        dataset_id: str,
        chart_type: str,
        column: Optional[str] = None,
        y_column: Optional[str] = None,
    ) -> Dict[str, Any]:
        path = resolve_dataset_local_path(self.settings, dataset_id, store=self.store)
        df = load_dataset(path)
        b64_png = render_matplotlib_chart(
            df=df,
            chart_type=chart_type,
            column=column,
            y_column=y_column,
        )
        return {
            "dataset_id": dataset_id,
            "chart_type": chart_type,
            "image_base64_png": b64_png,
        }

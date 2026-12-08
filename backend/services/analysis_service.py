"""Data cleaning, EDA, and chart rendering service."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Optional

from ai_modules.data_science.data_cleaning.cleaner import clean_dataset
from ai_modules.data_science.data_collection.loader import dataframe_to_records, load_dataset
from ai_modules.data_science.exploratory_data_analysis.eda import run_eda
from ai_modules.data_science.visualization.charts import (
    build_eda_chart_bundle,
    render_matplotlib_chart,
)
from backend.config.settings import Settings
from backend.database.metadata_store import MetadataStore
from backend.utils.file_manager import resolve_dataset_path


class AnalysisService:
    """Coordinate data cleaning, exploratory data analysis, and visualizations."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()
        self.store = MetadataStore(self.settings.datasets_dir / "metadata_registry.json")

    def run_exploratory_analysis(
        self,
        dataset_id: str,
        correlation_method: str = "pearson",
        include_charts: bool = True,
    ) -> Dict[str, Any]:
        path = resolve_dataset_path(self.settings.datasets_dir, dataset_id)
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
    ) -> Dict[str, Any]:
        path = resolve_dataset_path(self.settings.datasets_dir, dataset_id)
        df = load_dataset(path)
        cleaned_df, report = clean_dataset(
            df,
            drop_duplicates=drop_duplicates,
            missing_strategy=missing_strategy,
            type_map=type_map,
        )

        timestamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        out_name = f"{path.stem}_cleaned_{timestamp}.csv"
        out_path = self.settings.datasets_dir / "processed" / out_name
        cleaned_df.to_csv(out_path, index=False)

        cleaned_id = f"processed:{out_name}"
        self.store.save_dataset_record(
            cleaned_id,
            {
                "dataset_id": cleaned_id,
                "filename": out_name,
                "source_dataset_id": dataset_id,
                "category": "processed",
                "created_at": datetime.now(timezone.utc).isoformat(),
                "rows": int(cleaned_df.shape[0]),
                "columns": int(cleaned_df.shape[1]),
            },
        )

        return {
            "source_dataset_id": dataset_id,
            "cleaned_dataset_id": cleaned_id,
            "report": report,
            "preview": dataframe_to_records(cleaned_df, max_rows=10),
        }

    def render_chart(
        self,
        dataset_id: str,
        chart_type: str,
        column: Optional[str] = None,
        y_column: Optional[str] = None,
    ) -> Dict[str, Any]:
        path = resolve_dataset_path(self.settings.datasets_dir, dataset_id)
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

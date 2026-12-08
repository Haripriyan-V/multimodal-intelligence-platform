"""Decision Support synthesis service combining EDA, ML models, and predictions."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ai_modules.data_science.data_collection.loader import load_dataset
from ai_modules.data_science.exploratory_data_analysis.eda import run_eda
from ai_modules.decision_support import build_decision_report
from backend.config.settings import Settings
from backend.database.metadata_store import MetadataStore
from backend.services.ml_service import MLService
from backend.utils.file_manager import resolve_dataset_path


class DecisionService:
    """Orchestrate evidence-backed decision support report generation."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()
        self.store = MetadataStore(self.settings.datasets_dir / "metadata_registry.json")
        self.ml_service = MLService(settings)

    def generate_report(
        self,
        dataset_id: Optional[str] = None,
        model_id: Optional[str] = None,
        prediction_records: Optional[List[Dict[str, Any]]] = None,
        context_goal: Optional[str] = None,
    ) -> Dict[str, Any]:
        if not dataset_id and not model_id:
            raise ValueError("Provide at least one of 'dataset_id' or 'model_id'.")

        eda_summary: Optional[Dict[str, Any]] = None
        dataset_name: Optional[str] = None
        if dataset_id:
            eda_summary = self.store.get_eda_run(dataset_id)
            path = resolve_dataset_path(self.settings.datasets_dir, dataset_id)
            dataset_name = path.name
            if eda_summary is None:
                df = load_dataset(path)
                eda_summary = run_eda(df)
                self.store.save_eda_run(dataset_id, eda_summary)

        model_info: Optional[Dict[str, Any]] = None
        prediction_result: Optional[Dict[str, Any]] = None
        if model_id:
            model_info = self.ml_service.get_model_info(model_id)
            if prediction_records:
                prediction_result = self.ml_service.predict(
                    model_id=model_id,
                    records=prediction_records,
                )

        report = build_decision_report(
            dataset_name=dataset_name or dataset_id,
            eda_summary=eda_summary,
            model_info=model_info,
            prediction_result=prediction_result,
            context_goal=context_goal,
        )
        self.store.save_decision_report(report)
        return report

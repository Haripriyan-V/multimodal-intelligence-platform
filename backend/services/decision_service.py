"""Decision Support synthesis service combining EDA, ML, NLP, Vision, and domain signals."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from ai_modules.data_science.data_collection.loader import load_dataset
from ai_modules.data_science.exploratory_data_analysis.eda import run_eda
from ai_modules.decision_support import build_decision_report
from backend.config.settings import Settings
from backend.database.metadata_store import get_metadata_store
from backend.services.ml_service import MLService
from backend.storage import resolve_dataset_local_path


class DecisionService:
    """Orchestrate evidence-backed multimodal decision support report generation."""

    def __init__(self, settings: Settings):
        self.settings = settings
        self.settings.ensure_directories()
        self.store = get_metadata_store(self.settings)
        self.ml_service = MLService(settings)

    def generate_report(
        self,
        dataset_id: Optional[str] = None,
        model_id: Optional[str] = None,
        prediction_records: Optional[List[Dict[str, Any]]] = None,
        context_goal: Optional[str] = None,
        nlp_result: Optional[Dict[str, Any]] = None,
        vision_result: Optional[Dict[str, Any]] = None,
        model_comparison: Optional[Dict[str, Any]] = None,
        priorities: Optional[List[str]] = None,
        alternatives: Optional[List[str]] = None,
    ) -> Dict[str, Any]:
        if not dataset_id and not model_id and not nlp_result and not vision_result:
            raise ValueError(
                "Provide at least one input ('dataset_id', 'model_id', 'nlp_result', or 'vision_result')."
            )

        eda_summary: Optional[Dict[str, Any]] = None
        dataset_name: Optional[str] = None
        if dataset_id:
            eda_summary = self.store.get_eda_run(dataset_id)
            path = resolve_dataset_local_path(self.settings, dataset_id, store=self.store)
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
            nlp_result=nlp_result,
            vision_result=vision_result,
            model_comparison_raw=model_comparison,
            priorities=priorities,
            alternatives=alternatives,
        )
        self.store.save_decision_report(report)
        return report

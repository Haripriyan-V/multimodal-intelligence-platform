"""Versioned prompt templates and structured rendering utilities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class PromptTemplate:
    name: str
    version: str
    description: str
    system_instruction: str
    template: str
    required_variables: tuple[str, ...]

    def render(self, **variables: Any) -> Dict[str, str]:
        missing = [var for var in self.required_variables if var not in variables]
        if missing:
            raise ValueError(
                f"Prompt '{self.name}' is missing required variables: {missing}"
            )
        return {
            "name": self.name,
            "version": self.version,
            "system_prompt": self.system_instruction,
            "user_prompt": self.template.format(**variables),
        }


DEFAULT_TEMPLATES: Dict[str, PromptTemplate] = {
    "dataset_insight_summary": PromptTemplate(
        name="dataset_insight_summary",
        version="1.0.0",
        description="Summarize EDA findings and data quality issues accurately.",
        system_instruction=(
            "You are a senior data scientist. Summarize only verified metrics from the supplied JSON context "
            "and explicitly note data quality limitations."
        ),
        template=(
            "Dataset: {dataset_name}\n"
            "Goal: {goal}\n"
            "EDA Summary:\n{eda_context}\n\n"
            "Provide a concise executive summary and top 3 data preparation priorities."
        ),
        required_variables=("dataset_name", "goal", "eda_context"),
    ),
    "ml_model_explainer": PromptTemplate(
        name="ml_model_explainer",
        version="1.0.0",
        description="Explain ML model evaluation metrics and feature importances for stakeholders.",
        system_instruction=(
            "You are an ML engineer explaining model performance honestly. Never claim guaranteed future accuracy."
        ),
        template=(
            "Model ID: {model_id}\n"
            "Task & Algorithm: {task_type} ({algorithm})\n"
            "Metrics: {metrics}\n"
            "Top Feature Importances: {feature_importances}\n\n"
            "Explain model reliability, key drivers, and caveats in plain language."
        ),
        required_variables=("model_id", "task_type", "algorithm", "metrics", "feature_importances"),
    ),
    "decision_report_brief": PromptTemplate(
        name="decision_report_brief",
        version="1.0.0",
        description="Convert structured decision-support output into an executive briefing.",
        system_instruction=(
            "Synthesize recommendations strictly from the provided evidence and include all risk flags and limitations."
        ),
        template=(
            "Decision Context: {context_goal}\n"
            "Overall Risk Level: {risk_level}\n"
            "Recommendations: {recommendations}\n"
            "Limitations: {limitations}\n\n"
            "Draft a structured executive brief."
        ),
        required_variables=("context_goal", "risk_level", "recommendations", "limitations"),
    ),
}


def list_prompt_templates() -> List[Dict[str, Any]]:
    return [
        {
            "name": tpl.name,
            "version": tpl.version,
            "description": tpl.description,
            "required_variables": list(tpl.required_variables),
        }
        for tpl in DEFAULT_TEMPLATES.values()
    ]


def render_prompt(template_name: str, **variables: Any) -> Dict[str, str]:
    if template_name not in DEFAULT_TEMPLATES:
        raise ValueError(
            f"Unknown prompt template '{template_name}'. Available: {list(DEFAULT_TEMPLATES.keys())}"
        )
    return DEFAULT_TEMPLATES[template_name].render(**variables)

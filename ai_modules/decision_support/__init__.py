"""Decision Support module: synthesis, domain analytics, recommendations, risk analysis, and reporting."""

from ai_modules.decision_support.decision_models.comparator import compare_model_decisions
from ai_modules.decision_support.predictive_analytics.domain_analyzer import analyze_domain_signals
from ai_modules.decision_support.recommendation_engine.recommender import generate_recommendations
from ai_modules.decision_support.reporting.report_builder import build_decision_report
from ai_modules.decision_support.risk_analysis.risk_assessor import assess_uncertainty_and_risk

__all__ = [
    "analyze_domain_signals",
    "compare_model_decisions",
    "generate_recommendations",
    "assess_uncertainty_and_risk",
    "build_decision_report",
]

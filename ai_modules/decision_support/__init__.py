"""Decision Support module: synthesis, recommendations, risk analysis, and reporting."""

from ai_modules.decision_support.recommendation_engine.recommender import generate_recommendations
from ai_modules.decision_support.reporting.report_builder import build_decision_report
from ai_modules.decision_support.risk_analysis.risk_assessor import assess_uncertainty_and_risk

__all__ = [
    "generate_recommendations",
    "assess_uncertainty_and_risk",
    "build_decision_report",
]

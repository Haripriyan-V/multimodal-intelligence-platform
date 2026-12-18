"""Unit tests for the Decision Support module (Phase 6)."""

from ai_modules.decision_support import build_decision_report


def test_decision_report_with_missing_data_and_low_confidence_prediction():
    eda_summary = {
        "overview": {"rows": 25, "columns": 5, "duplicate_rows": 2},
        "missing_values": {
            "overall_missing_percentage": 12.5,
            "columns_with_missing": ["monthly_spend"],
        },
        "correlations": {
            "strong_correlations": [
                {
                    "feature_a": "tenure_months",
                    "feature_b": "churn",
                    "correlation": -0.82,
                    "direction": "negative",
                    "strength": "very_strong",
                }
            ]
        },
        "outliers": {"monthly_spend": {"outlier_percentage": 8.0}},
    }
    model_info = {
        "model_id": "cls_rf_01",
        "task_type": "classification",
        "algorithm": "random_forest",
        "target_column": "churn",
        "test_samples": 5,
        "metrics": {"accuracy": 0.6, "f1_weighted": 0.58},
        "feature_importances": [{"feature": "num__tenure_months", "importance": 0.45}],
    }
    prediction_result = {
        "algorithm": "random_forest",
        "count": 1,
        "predictions": [{"row_index": 0, "prediction": "1", "confidence": 0.55}],
    }

    report = build_decision_report(
        dataset_name="churn.csv",
        eda_summary=eda_summary,
        model_info=model_info,
        prediction_result=prediction_result,
        context_goal="Customer retention triage",
    )

    assert report["overall_risk_level"] == "high"
    assert report["confidence_score"] == 0.55
    rec_ids = {r["id"] for r in report["recommendations"]}
    assert "REC-DATA-MISSING" in rec_ids
    assert "REC-DATA-DEDUP" in rec_ids
    assert "REC-ML-DRIVERS" in rec_ids
    assert "REC-PRED-REVIEW" in rec_ids
    assert len(report["limitations"]) >= 3
    assert "Decision Support Report" in report["markdown_report"]


def test_decision_report_baseline_when_minimal_inputs():
    report = build_decision_report(context_goal="Explore options")
    assert report["overall_risk_level"] == "low"
    assert report["recommendations"][0]["id"] == "REC-BASELINE"
    assert len(report["limitations"]) >= 2


def test_decision_report_financial_domain_and_multimodal_signals():
    eda_summary = {
        "overview": {
            "rows": 120,
            "columns": 4,
            "column_names": ["close_price", "volume", "volatility", "target"],
            "duplicate_rows": 0,
        },
        "missing_values": {"overall_missing_percentage": 0.0, "columns_with_missing": []},
        "statistical_summary": {
            "numeric": {
                "close_price": {"mean": 150.0, "std": 30.0},
                "volatility": {"mean": 0.25, "std": 0.15},
            }
        },
        "correlations": {"strong_correlations": []},
        "outliers": {"volatility": {"outlier_count": 4, "outlier_percentage": 3.3}},
    }
    nlp_result = {
        "sentiment": {"label": "negative", "confidence": 0.85, "negative_matches": ["decline", "risk"]},
        "ner": {"entity_counts": {"ORG": 2}},
    }
    report = build_decision_report(
        dataset_name="market_sample.csv",
        eda_summary=eda_summary,
        nlp_result=nlp_result,
        context_goal="Evaluate market risk",
    )
    assert "financial_market_analytics" in report["detected_domains"]
    assert any("investment advice" in lim.lower() for lim in report["limitations"])
    rec_ids = {r["id"] for r in report["recommendations"]}
    assert "REC-NLP-SENTIMENT" in rec_ids
    assert "REC-DOMAIN-FINANCIAL_MARKET_ANALYTICS" in rec_ids

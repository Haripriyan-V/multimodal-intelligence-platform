"""Unit tests for the Machine Learning module (Phase 3)."""

from pathlib import Path

import pytest

from ai_modules.data_science import load_dataset
from ai_modules.machine_learning import (
    compare_models,
    list_saved_models,
    predict_from_records,
    suggest_task_for_target,
    train_model,
)

CHURN_SAMPLE = Path("datasets/sample/customer_churn_sample.csv")
HOUSING_SAMPLE = Path("datasets/sample/housing_metrics_sample.csv")


def test_classification_training_and_prediction(tmp_path: Path):
    df = load_dataset(CHURN_SAMPLE)
    result = train_model(
        df=df,
        task_type="classification",
        algorithm="random_forest",
        target_column="churn",
        test_size=0.25,
        models_dir=tmp_path,
    )

    assert result["task_type"] == "classification"
    assert result["train_samples"] + result["test_samples"] == len(df)
    assert "accuracy" in result["metrics"]
    assert "f1_weighted" in result["metrics"]
    assert Path(result["artifact_path"]).exists()
    assert len(result["feature_importances"]) > 0

    pred = predict_from_records(
        model_id_or_path=result["model_id"],
        records=[
            {
                "age": 24,
                "tenure_months": 2,
                "monthly_spend": 90.0,
                "support_tickets": 5,
                "contract_type": "Month-to-Month",
                "region": "South",
            }
        ],
        models_dir=tmp_path,
    )
    assert pred["count"] == 1
    assert pred["predictions"][0]["prediction"] in {"0", "1"}
    assert "confidence" in pred["predictions"][0]
    assert 0.0 <= pred["predictions"][0]["confidence"] <= 1.0


def test_regression_training_and_prediction(tmp_path: Path):
    df = load_dataset(HOUSING_SAMPLE)
    result = train_model(
        df=df,
        task_type="regression",
        algorithm="ridge",
        target_column="property_price",
        test_size=0.2,
        models_dir=tmp_path,
    )

    assert result["task_type"] == "regression"
    assert {"mae", "mse", "rmse", "r2"}.issubset(result["metrics"].keys())
    assert result["metrics"]["r2"] > 0.7

    pred = predict_from_records(
        model_id_or_path=result["model_id"],
        records=[
            {
                "area_sqft": 2000,
                "bedrooms": 4,
                "bathrooms": 3,
                "house_age_years": 6,
                "distance_city_km": 5.0,
                "neighborhood": "Downtown",
            }
        ],
        models_dir=tmp_path,
    )
    assert pred["count"] == 1
    assert isinstance(pred["predictions"][0]["prediction"], float)


def test_clustering_training_and_listing(tmp_path: Path):
    df = load_dataset(HOUSING_SAMPLE)
    kmeans_res = train_model(
        df=df,
        task_type="clustering",
        algorithm="kmeans",
        n_clusters=3,
        models_dir=tmp_path,
    )
    assert kmeans_res["metrics"]["n_clusters_found"] == 3
    assert kmeans_res["supports_out_of_sample_prediction"] is True

    agg_res = train_model(
        df=df,
        task_type="clustering",
        algorithm="agglomerative",
        n_clusters=3,
        models_dir=tmp_path,
    )
    assert agg_res["supports_out_of_sample_prediction"] is False

    with pytest.raises(ValueError, match="does not support out-of-sample prediction"):
        predict_from_records(
            model_id_or_path=agg_res["model_id"],
            records=[
                {
                    "area_sqft": 1500,
                    "bedrooms": 3,
                    "bathrooms": 2,
                    "house_age_years": 10,
                    "distance_city_km": 8.0,
                    "neighborhood": "Midtown",
                    "property_price": 300000,
                }
            ],
            models_dir=tmp_path,
        )

    saved = list_saved_models(models_dir=tmp_path)
    assert len(saved) == 2


def test_prediction_missing_feature_raises(tmp_path: Path):
    df = load_dataset(HOUSING_SAMPLE)
    res = train_model(
        df=df,
        task_type="regression",
        algorithm="linear_regression",
        target_column="property_price",
        models_dir=tmp_path,
    )
    with pytest.raises(ValueError, match="missing required features"):
        predict_from_records(
            model_id_or_path=res["model_id"],
            records=[{"area_sqft": 1200}],
            models_dir=tmp_path,
        )


def test_target_suitability_tuning_comparison_and_chart(tmp_path: Path):
    housing_df = load_dataset(HOUSING_SAMPLE)
    suggestion = suggest_task_for_target(housing_df, "property_price")
    assert suggestion["recommended_task"] == "regression"

    with pytest.raises(ValueError, match="unsuitable for classification"):
        train_model(
            df=housing_df,
            task_type="classification",
            algorithm="random_forest",
            target_column="property_price",
            models_dir=tmp_path,
        )

    churn_df = load_dataset(CHURN_SAMPLE)
    tuned = train_model(
        df=churn_df,
        task_type="classification",
        algorithm="logistic_regression",
        target_column="churn",
        tune_hyperparameters=True,
        models_dir=tmp_path,
    )
    assert tuned["tuned"] is True
    assert tuned["best_params"] is not None
    assert tuned["performance_chart_base64"] is not None

    comp = compare_models(
        df=housing_df,
        task_type="regression",
        target_column="property_price",
        algorithms=["linear_regression", "ridge"],
        models_dir=tmp_path,
    )
    assert len(comp["comparison"]) == 2
    assert comp["comparison"][0]["rank"] == 1
    assert comp["best_model"]["performance_chart_base64"] is not None

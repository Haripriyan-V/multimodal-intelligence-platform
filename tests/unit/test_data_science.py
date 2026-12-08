"""Unit tests for the Data Science module (Phase 2)."""

from pathlib import Path
import base64

import numpy as np
import pandas as pd
import pytest

from ai_modules.data_science import (
    build_eda_chart_bundle,
    clean_dataset,
    compute_correlation_analysis,
    compute_statistical_summary,
    convert_dtypes,
    detect_missing_values,
    engineer_features,
    handle_missing_values,
    load_dataset,
    load_dataset_with_metadata,
    remove_duplicates,
    render_matplotlib_chart,
    run_eda,
    validate_dataframe,
)


@pytest.fixture
def sample_df() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "age": [25, 30, np.nan, 40, 30, 55],
            "income": [50000.0, 62000.0, 58000.0, np.nan, 62000.0, 120000.0],
            "segment": ["A", "B", "A", None, "B", "C"],
            "joined_at": ["2024-01-01", "2024-02-15", "2024-03-10", "2024-04-05", "2024-02-15", "2024-06-20"],
            "score": ["10", "20", "30", "40", "20", "50"],
        }
    )


def test_load_csv_and_excel(tmp_path: Path, sample_df: pd.DataFrame):
    csv_path = tmp_path / "test.csv"
    xlsx_path = tmp_path / "test.xlsx"
    sample_df.to_csv(csv_path, index=False)
    sample_df.to_excel(xlsx_path, index=False)

    df_csv, meta_csv = load_dataset_with_metadata(csv_path)
    df_xlsx = load_dataset(xlsx_path)

    assert df_csv.shape == (6, 5)
    assert df_xlsx.shape == (6, 5)
    assert meta_csv["source_name"] == "test.csv"
    assert meta_csv["rows"] == 6
    assert len(meta_csv["preview"]) == 6


def test_load_invalid_file_raises(tmp_path: Path):
    bad_ext = tmp_path / "data.txt"
    bad_ext.write_text("hello", encoding="utf-8")
    with pytest.raises(ValueError, match="Unsupported file format"):
        load_dataset(bad_ext)

    with pytest.raises(FileNotFoundError):
        load_dataset(tmp_path / "missing.csv")


def test_validate_dataframe_errors():
    empty_df = pd.DataFrame(columns=["a", "b"])
    with pytest.raises(ValueError, match="at least 1 row"):
        validate_dataframe(empty_df)

    df = pd.DataFrame({"a": [1, 2]})
    with pytest.raises(ValueError, match="Missing required columns"):
        validate_dataframe(df, required_columns=["a", "b"])


def test_missing_detection_cleaning_and_dedup(sample_df: pd.DataFrame):
    missing_report = detect_missing_values(sample_df)
    assert missing_report["total_missing"] == 3
    assert set(missing_report["columns_with_missing"]) == {"age", "income", "segment"}

    deduped, removed = remove_duplicates(sample_df)
    assert removed == 1
    assert len(deduped) == 5

    imputed, impute_report = handle_missing_values(deduped, strategy="auto")
    assert impute_report["missing_after"] == 0
    assert imputed.isna().sum().sum() == 0

    converted, applied = convert_dtypes(imputed, {"score": "int", "joined_at": "datetime"})
    assert "int" in applied["score"]
    assert "datetime" in applied["joined_at"]


def test_clean_dataset_pipeline(sample_df: pd.DataFrame):
    cleaned, report = clean_dataset(
        sample_df,
        drop_duplicates=True,
        missing_strategy="auto",
        type_map={"score": "int", "joined_at": "datetime"},
    )
    assert report["duplicates_removed"] == 1
    assert report["missing_handling"]["missing_after"] == 0
    assert len(cleaned) == 5


def test_eda_statistics_correlation_and_charts(sample_df: pd.DataFrame):
    cleaned, _ = clean_dataset(sample_df, type_map={"score": "int", "joined_at": "datetime"})
    stats = compute_statistical_summary(cleaned)
    assert "age" in stats["numeric"]
    assert "segment" in stats["categorical"]

    corr = compute_correlation_analysis(cleaned, method="pearson", threshold=0.3)
    assert "age" in corr["columns"]
    assert isinstance(corr["matrix"], dict)

    eda = run_eda(cleaned)
    assert eda["overview"]["rows"] == 5
    assert "outliers" in eda

    bundle = build_eda_chart_bundle(cleaned)
    assert len(bundle["histograms"]) >= 1
    assert len(bundle["bar_charts"]) >= 1

    b64_png = render_matplotlib_chart(cleaned, chart_type="histogram", column="age")
    raw_bytes = base64.b64decode(b64_png)
    assert raw_bytes[:4] == b"\x89PNG"


def test_feature_engineering(sample_df: pd.DataFrame):
    cleaned, _ = clean_dataset(sample_df, type_map={"score": "int", "joined_at": "datetime"})
    transformed, feat_names, _, summary = engineer_features(
        cleaned,
        target_column="score",
        scaling="standard",
        encoding="onehot",
        extract_dates=True,
    )
    assert "score" in transformed.columns
    assert summary["engineered_feature_count"] == len(feat_names)
    assert len(summary["created_date_features"]) == 4

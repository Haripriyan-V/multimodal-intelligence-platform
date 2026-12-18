"""Data Science module: ingestion, cleaning, EDA, visualization, and feature engineering."""

from ai_modules.data_science.data_cleaning.cleaner import (
    clean_dataset,
    convert_dtypes,
    detect_missing_values,
    handle_missing_values,
    handle_outliers_iqr,
    remove_duplicates,
)
from ai_modules.data_science.data_collection.loader import (
    get_dataset_metadata,
    load_dataset,
    load_dataset_with_metadata,
    validate_dataframe,
)
from ai_modules.data_science.exploratory_data_analysis.eda import (
    compute_correlation_analysis,
    compute_statistical_summary,
    detect_outliers_iqr,
    generate_analytical_summary,
    run_eda,
)
from ai_modules.data_science.feature_engineering.engineer import (
    build_preprocessing_pipeline,
    engineer_features,
    extract_datetime_features,
    infer_feature_types,
    transform_numeric_columns,
)
from ai_modules.data_science.visualization.charts import (
    build_categorical_bar_data,
    build_eda_chart_bundle,
    build_histogram_data,
    build_scatter_data,
    render_matplotlib_chart,
)

__all__ = [
    "load_dataset",
    "load_dataset_with_metadata",
    "validate_dataframe",
    "get_dataset_metadata",
    "detect_missing_values",
    "handle_missing_values",
    "handle_outliers_iqr",
    "remove_duplicates",
    "convert_dtypes",
    "clean_dataset",
    "compute_statistical_summary",
    "compute_correlation_analysis",
    "detect_outliers_iqr",
    "generate_analytical_summary",
    "run_eda",
    "build_histogram_data",
    "build_categorical_bar_data",
    "build_scatter_data",
    "build_eda_chart_bundle",
    "render_matplotlib_chart",
    "infer_feature_types",
    "extract_datetime_features",
    "build_preprocessing_pipeline",
    "engineer_features",
    "transform_numeric_columns",
]

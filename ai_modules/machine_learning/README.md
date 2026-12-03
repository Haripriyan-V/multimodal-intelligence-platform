# Machine Learning (`ai_modules/machine_learning/`)

## Responsibility

The `machine_learning/` module provides classical and ensemble predictive modeling capabilities over structured and engineered feature sets, covering the full lifecycle from model training and validation to batch and real-time inference.

## Directory Layout

- `classification/` — Binary and multi-class classifiers (e.g., Logistic Regression, Random Forest, XGBoost).
- `regression/` — Continuous target prediction algorithms and forecasting estimators.
- `clustering/` — Unsupervised segmentation and pattern discovery (e.g., K-Means, DBSCAN, hierarchical clustering).
- `model_training/` — Reproducible training loops, hyperparameter tuning, and cross-validation pipelines.
- `model_evaluation/` — Performance metric computation (accuracy, F1, ROC-AUC, RMSE, silhouette score) and comparison utilities.
- `prediction/` — Inference loaders and prediction wrappers consuming saved artifacts from `models/`.

## Intended Future Implementation

- Standardize estimator wrappers using Scikit-learn and XGBoost with serialized artifacts stored under `models/trained/` and `models/model_configs/`.
- Integrate evaluation reports and feature importance outputs into the backend API and decision-support layer.

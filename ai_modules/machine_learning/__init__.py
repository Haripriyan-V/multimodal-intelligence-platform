"""Machine Learning module: classification, regression, clustering, training, evaluation, prediction."""

from ai_modules.machine_learning.classification.classifiers import (
    CLASSIFICATION_ALGORITHMS,
    get_classifier,
)
from ai_modules.machine_learning.clustering.clusterers import (
    CLUSTERING_ALGORITHMS,
    get_clusterer,
)
from ai_modules.machine_learning.model_evaluation.evaluator import (
    evaluate_classification,
    evaluate_clustering,
    evaluate_regression,
    extract_feature_importances,
)
from ai_modules.machine_learning.model_training.trainer import (
    list_saved_models,
    train_model,
)
from ai_modules.machine_learning.prediction.predictor import (
    load_model_bundle,
    predict_from_records,
)
from ai_modules.machine_learning.regression.regressors import (
    REGRESSION_ALGORITHMS,
    get_regressor,
)

__all__ = [
    "CLASSIFICATION_ALGORITHMS",
    "REGRESSION_ALGORITHMS",
    "CLUSTERING_ALGORITHMS",
    "get_classifier",
    "get_regressor",
    "get_clusterer",
    "evaluate_classification",
    "evaluate_regression",
    "evaluate_clustering",
    "extract_feature_importances",
    "train_model",
    "list_saved_models",
    "load_model_bundle",
    "predict_from_records",
]

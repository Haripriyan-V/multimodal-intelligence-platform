"""Image classification submodule."""

from ai_modules.computer_vision.image_classification.classifier import (
    BaseImageClassifier,
    classify_image_extensible,
    classify_image_pretrained,
    extract_image_features,
)

__all__ = [
    "BaseImageClassifier",
    "classify_image_extensible",
    "classify_image_pretrained",
    "extract_image_features",
]

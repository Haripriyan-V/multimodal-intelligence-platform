"""Computer Vision module: image preprocessing and extensible classification interface."""

from ai_modules.computer_vision.image_classification.classifier import (
    BaseImageClassifier,
    classify_image_extensible,
)
from ai_modules.computer_vision.image_processing.preprocessor import (
    SUPPORTED_IMAGE_EXTENSIONS,
    preprocess_image,
)

__all__ = [
    "SUPPORTED_IMAGE_EXTENSIONS",
    "preprocess_image",
    "BaseImageClassifier",
    "classify_image_extensible",
]

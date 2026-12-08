"""Image classification submodule."""

from ai_modules.computer_vision.image_classification.classifier import (
    BaseImageClassifier,
    classify_image_extensible,
)

__all__ = ["BaseImageClassifier", "classify_image_extensible"]

"""Extensible image classification interface without fabricated predictions."""

from __future__ import annotations

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np

from ai_modules.computer_vision.image_processing.preprocessor import preprocess_image


class BaseImageClassifier(ABC):
    """Abstract base interface for future PyTorch/TensorFlow/YOLO image classifiers."""

    @abstractmethod
    def is_ready(self) -> bool:
        """Return True if pretrained weights or trained model artifacts are loaded."""

    @abstractmethod
    def predict(self, image_tensor: np.ndarray) -> List[Dict[str, Any]]:
        """Return top predicted classes and confidence scores."""


def classify_image_extensible(
    source: Union[str, Path, bytes],
    target_size: Tuple[int, int] = (224, 224),
    pretrained_weights_dir: Union[str, Path] = "models/pretrained",
    classifier: Optional[BaseImageClassifier] = None,
) -> Dict[str, Any]:
    """Preprocess an image and run classification if a pretrained model is registered."""
    tensor, preprocessing_metadata = preprocess_image(
        source=source,
        target_size=target_size,
        normalize=True,
    )

    if classifier is not None and classifier.is_ready():
        predictions = classifier.predict(tensor)
        return {
            "status": "completed",
            "preprocessing": preprocessing_metadata,
            "predictions": predictions,
            "requirements": [],
        }

    weights_dir = Path(pretrained_weights_dir)
    available_weights = (
        [p.name for p in weights_dir.iterdir() if p.is_file() and p.suffix in {".pt", ".pth", ".onnx", ".h5"}]
        if weights_dir.exists()
        else []
    )

    return {
        "status": "pretrained_model_required",
        "preprocessing": preprocessing_metadata,
        "predictions": [],
        "available_pretrained_weights": available_weights,
        "requirements": [
            "Image preprocessing and tensor normalization completed locally.",
            "Semantic image classification requires pretrained deep learning weights (PyTorch/TorchVision, TensorFlow, or YOLO) placed under models/pretrained/ or a labeled training dataset.",
        ],
    }

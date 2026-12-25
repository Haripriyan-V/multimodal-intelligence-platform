"""Pretrained Torchvision image classification and CNN feature extraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np

from ai_modules.computer_vision.image_processing.preprocessor import (
    _compute_image_metadata,
    _open_image,
    preprocess_image,
)


class BaseImageClassifier(ABC):
    """Abstract base interface for Torchvision/YOLO/custom image classifiers."""

    @abstractmethod
    def is_ready(self) -> bool:
        """Return True if pretrained weights or trained model artifacts are loaded."""

    @abstractmethod
    def predict(self, image_tensor: np.ndarray) -> List[Dict[str, Any]]:
        """Return top predicted classes and confidence scores."""


@lru_cache(maxsize=1)
def _load_mobilenet_v3():
    import torch
    from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    weights = MobileNet_V3_Small_Weights.DEFAULT
    model = mobilenet_v3_small(weights=weights)
    model.to(device)
    model.eval()
    return model, weights, torch, device


def classify_image_pretrained(
    source: Union[str, Path, bytes],
    top_k: int = 5,
) -> Dict[str, Any]:
    """Classify a general image using pretrained Torchvision MobileNetV3-Small (ImageNet-1K)."""
    if top_k < 1 or top_k > 10:
        raise ValueError("top_k must be between 1 and 10.")

    pil_raw = _open_image(source)
    _, preprocessing_metadata = _compute_image_metadata(
        pil_raw, target_size=(224, 224), normalize=True
    )
    pil_img = pil_raw.convert("RGB")

    try:
        loaded = _load_mobilenet_v3()
        if len(loaded) == 4:
            model, weights, torch, device = loaded
        else:
            model, weights, torch = loaded
            device = torch.device("cpu")

        preprocess_tf = weights.transforms()
        batch = preprocess_tf(pil_img).unsqueeze(0).to(device)

        with torch.no_grad():
            logits = model(batch)
            probs = torch.softmax(logits, dim=1)[0]
            top_probs, top_idxs = torch.topk(probs, k=top_k)

        categories = weights.meta.get("categories", [])
        predictions = [
            {
                "rank": idx + 1,
                "class_id": int(cls_idx),
                "label": categories[int(cls_idx)] if int(cls_idx) < len(categories) else str(int(cls_idx)),
                "confidence": round(float(prob), 4),
            }
            for idx, (prob, cls_idx) in enumerate(zip(top_probs.tolist(), top_idxs.tolist()))
        ]
        return {
            "status": "completed",
            "task_domain": "general_imagenet_1k",
            "model": "torchvision:mobilenet_v3_small (ImageNet-1K)",
            "preprocessing": preprocessing_metadata,
            "predictions": predictions,
            "notice": "General-purpose ImageNet-1K object/scene classification; use Plant Disease Detection for crop diagnosis.",
            "requirements": [],
        }
    except Exception as exc:
        return {
            "status": "pretrained_model_required",
            "task_domain": "general_imagenet_1k",
            "model": "torchvision:mobilenet_v3_small",
            "preprocessing": preprocessing_metadata,
            "predictions": [],
            "requirements": [
                f"Pretrained Torchvision weights could not be loaded ({exc}).",
                "Ensure torch/torchvision are installed and ImageNet weights are cached or downloadable.",
            ],
        }


def extract_image_features(source: Union[str, Path, bytes]) -> Dict[str, Any]:
    """Extract a 576-D CNN feature embedding vector using MobileNetV3-Small backbone."""
    pil_img = _open_image(source).convert("RGB")
    try:
        loaded = _load_mobilenet_v3()
        if len(loaded) == 4:
            model, weights, torch, device = loaded
        else:
            model, weights, torch = loaded
            device = torch.device("cpu")

        preprocess_tf = weights.transforms()
        batch = preprocess_tf(pil_img).unsqueeze(0).to(device)

        with torch.no_grad():
            feats = model.features(batch)
            pooled = model.avgpool(feats).flatten(1)[0].cpu().numpy()
    except Exception as exc:
        return {
            "status": "pretrained_model_required",
            "model": "torchvision:mobilenet_v3_small_backbone",
            "embedding_dim": 0,
            "l2_norm": 0.0,
            "mean": 0.0,
            "std": 0.0,
            "sample_values": [],
            "requirements": [
                f"Pretrained Torchvision weights could not be loaded ({exc}).",
            ],
        }

    l2_norm = float(np.linalg.norm(pooled))
    return {
        "status": "completed",
        "model": "torchvision:mobilenet_v3_small_backbone",
        "embedding_dim": int(pooled.shape[0]),
        "l2_norm": round(l2_norm, 4),
        "mean": round(float(np.mean(pooled)), 4),
        "std": round(float(np.std(pooled)), 4),
        "sample_values": [round(float(v), 4) for v in pooled[:12]],
    }


def classify_image_extensible(
    source: Union[str, Path, bytes],
    target_size: Tuple[int, int] = (224, 224),
    pretrained_weights_dir: Union[str, Path] = "models/pretrained",
    classifier: Optional[BaseImageClassifier] = None,
) -> Dict[str, Any]:
    """Classify an image with custom classifier if supplied, else pretrained MobileNetV3 or honest fallback."""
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
    if weights_dir.exists() and str(pretrained_weights_dir) != "models/pretrained":
        available_weights = [
            p.name for p in weights_dir.iterdir()
            if p.is_file() and p.suffix in {".pt", ".pth", ".onnx", ".h5", ".bin", ".safetensors"}
        ]
        if not available_weights:
            return {
                "status": "pretrained_model_required",
                "preprocessing": preprocessing_metadata,
                "predictions": [],
                "available_pretrained_weights": [],
                "requirements": [
                    "Image preprocessing and tensor normalization completed locally.",
                    "Semantic image classification requires pretrained deep learning weights or Torchvision cache.",
                ],
            }

    return classify_image_pretrained(source=source, top_k=5)

"""Plant leaf presence validation and image quality assessment."""

from __future__ import annotations

from functools import lru_cache
import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Union

import numpy as np

from ai_modules.computer_vision.image_processing.preprocessor import _open_image

logger = logging.getLogger(__name__)

DEFAULT_PRETRAINED_DIR = Path(__file__).resolve().parents[3] / "models" / "pretrained"
LEAF_GATE_FILENAME = "plant_disease_leaf_gate.json"

# Explicit non-botanical ImageNet labels that indicate non-leaf subjects when dominant
_NON_LEAF_IMAGENET_HINTS = {
    "moving van", "police van", "minivan", "sports car", "convertible", "pickup",
    "trailer truck", "garbage truck", "fire engine", "school bus", "trolleybus",
    "airliner", "warplane", "container ship", "ocean liner", "speedboat", "bicycle",
    "motor scooter", "moped", "french loaf", "bagel", "pretzel", "cheeseburger",
    "hotdog", "pizza", "ice cream", "chocolate sauce", "espresso", "cup", "coffee mug",
    "plate", "frying pan", "wok", "crock pot", "mixing bowl", "laptop", "notebook",
    "desktop computer", "cellular telephone", "cassette player", "television",
    "english foxhound", "beagle", "golden retriever", "labrador retriever",
    "german shepherd", "tabby", "persian cat", "siamese cat", "egyptian cat",
    "lion", "tiger", "elephant", "zebra", "giraffe", "bear", "horse", "cow",
    "grey whale", "dugong", "bath towel", "milk can", "chain saw",
}


@lru_cache(maxsize=4)
def _load_leaf_gate_config(gate_path_str: str) -> Dict[str, Any]:
    path = Path(gate_path_str)
    if not path.exists():
        raise FileNotFoundError(f"Leaf gate config not found at {path}")
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _load_mobilenet_v3_backbone():
    import torch
    from torchvision.models import MobileNet_V3_Small_Weights, mobilenet_v3_small

    weights = MobileNet_V3_Small_Weights.DEFAULT
    model = mobilenet_v3_small(weights=weights)
    model.eval()
    return model, weights, torch


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + float(np.exp(-z)))
    ez = float(np.exp(z))
    return ez / (1.0 + ez)


def validate_plant_leaf(
    source: Union[str, Path, bytes],
    weights_dir: Union[str, Path] = DEFAULT_PRETRAINED_DIR,
) -> Dict[str, Any]:
    """Verify whether an image contains a clear plant leaf suitable for disease classification."""
    import cv2

    pil_img = _open_image(source).convert("RGB")
    width, height = pil_img.size
    quality_warnings: List[str] = []

    if min(width, height) < 32:
        return {
            "status": "rejected",
            "is_plant_leaf": False,
            "leaf_confidence": 0.0,
            "rejection_reason": "Image resolution is too small (minimum 32x32 pixels required).",
            "message": "No supported plant leaf detected. Please upload a clear plant leaf image.",
            "image_quality": {"width": width, "height": height, "sharpness_laplacian_var": 0.0},
            "quality_warnings": ["Resolution below 32x32 pixels."],
        }

    rgb_224 = np.asarray(pil_img.resize((224, 224)), dtype=np.uint8)
    hsv = cv2.cvtColor(rgb_224, cv2.COLOR_RGB2HSV)
    h_ch, s_ch, v_ch = hsv[:, :, 0], hsv[:, :, 1], hsv[:, :, 2]

    green_ratio = float(np.mean((h_ch >= 24) & (h_ch <= 95) & (s_ch >= 25) & (v_ch >= 25)))
    leaf_tone_ratio = float(np.mean((h_ch >= 12) & (h_ch <= 95) & (s_ch >= 25) & (v_ch >= 25)))
    sat_mean = float(np.mean(s_ch) / 255.0)
    gray = cv2.cvtColor(rgb_224, cv2.COLOR_RGB2GRAY)
    gray_std = float(np.std(gray))
    mean_brightness = float(np.mean(gray) / 255.0)
    laplacian_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    edge_var_norm = float(min(laplacian_var, 5000.0) / 5000.0)

    if gray_std < 8.0:
        return {
            "status": "rejected",
            "is_plant_leaf": False,
            "leaf_confidence": 0.0,
            "rejection_reason": "Image has uniform or blank pixel content without leaf structure.",
            "message": "No supported plant leaf detected. Please upload a clear plant leaf image.",
            "image_quality": {
                "width": width,
                "height": height,
                "gray_std": round(gray_std, 2),
                "mean_brightness": round(mean_brightness, 4),
                "sharpness_laplacian_var": round(laplacian_var, 2),
                "green_ratio": round(green_ratio, 4),
                "leaf_tone_ratio": round(leaf_tone_ratio, 4),
            },
            "quality_warnings": ["Image lacks visual detail or contrast."],
        }

    if laplacian_var < 35.0:
        quality_warnings.append("Image appears blurry or low-detail; a sharper leaf photo improves accuracy.")
    if mean_brightness < 0.15 or mean_brightness > 0.90:
        quality_warnings.append("Image lighting is extreme (very dark or overexposed).")
    if min(width, height) < 112:
        quality_warnings.append("Image resolution is low (<112px); accuracy may be reduced.")

    # Resolve leaf gate config
    weights_folder = Path(weights_dir)
    gate_path = weights_folder / LEAF_GATE_FILENAME
    if not gate_path.exists():
        gate_path = DEFAULT_PRETRAINED_DIR / LEAF_GATE_FILENAME

    try:
        gate_cfg = _load_leaf_gate_config(str(gate_path))
        model, weights, torch = _load_mobilenet_v3_backbone()
        tf = weights.transforms()
        batch = tf(pil_img).unsqueeze(0)

        with torch.no_grad():
            feats = model.features(batch)
            pooled = model.avgpool(feats).flatten(1)
            emb = pooled[0].cpu().numpy()
            im_logits = model.classifier(pooled)[0]
            im_probs = torch.softmax(im_logits, dim=0)
            im_conf, im_idx = torch.max(im_probs, dim=0)

        im_cats = weights.meta.get("categories", [])
        im_label = str(im_cats[int(im_idx)]) if int(im_idx) < len(im_cats) else ""
        im_conf_val = float(im_conf.item())

        emb_norm = emb / (np.linalg.norm(emb) + 1e-8)
        feat_vec = np.concatenate(
            [
                emb_norm.astype(np.float64),
                np.array([green_ratio, leaf_tone_ratio, sat_mean, edge_var_norm], dtype=np.float64),
            ]
        )
        mean = np.asarray(gate_cfg["scaler_mean"], dtype=np.float64)
        scale = np.asarray(gate_cfg["scaler_scale"], dtype=np.float64)
        coef = np.asarray(gate_cfg["coef"], dtype=np.float64)
        intercept = float(gate_cfg["intercept"])

        z = float(np.dot((feat_vec - mean) / np.where(scale == 0, 1.0, scale), coef) + intercept)
        leaf_prob = _sigmoid(z)
        threshold = float(gate_cfg.get("threshold", 0.60))
        min_leaf_tone = float(gate_cfg.get("min_leaf_tone_ratio", 0.08))

        # Strong non-leaf semantic veto when ImageNet spots a clear non-plant object with low foliage
        non_plant_veto = (
            im_label.lower() in _NON_LEAF_IMAGENET_HINTS
            and im_conf_val >= 0.45
            and green_ratio < 0.25
        )
        is_leaf = (
            (leaf_prob >= threshold)
            and (leaf_tone_ratio >= min_leaf_tone)
            and not non_plant_veto
        )
        rejection_reason = None
        if not is_leaf:
            if non_plant_veto:
                rejection_reason = (
                    f"Image appears to contain a non-plant subject ('{im_label}') rather than a plant leaf."
                )
            elif leaf_tone_ratio < min_leaf_tone:
                rejection_reason = "Insufficient plant foliage color tones detected in the image."
            else:
                rejection_reason = "Visual features do not match a clear plant leaf."

        return {
            "status": "valid_leaf" if is_leaf else "rejected",
            "is_plant_leaf": bool(is_leaf),
            "leaf_confidence": round(leaf_prob, 4),
            "calibrated_threshold": threshold,
            "rejection_reason": rejection_reason,
            "message": (
                "Plant leaf detected and verified for disease analysis."
                if is_leaf
                else "No supported plant leaf detected. Please upload a clear plant leaf image."
            ),
            "image_quality": {
                "width": width,
                "height": height,
                "gray_std": round(gray_std, 2),
                "mean_brightness": round(mean_brightness, 4),
                "sharpness_laplacian_var": round(laplacian_var, 2),
                "is_blurry": laplacian_var < 35.0,
                "green_ratio": round(green_ratio, 4),
                "leaf_tone_ratio": round(leaf_tone_ratio, 4),
            },
            "quality_warnings": quality_warnings,
        }
    except Exception as exc:
        logger.warning("Leaf validation could not execute full model gate (%s).", exc)
        return {
            "status": "model_unavailable",
            "is_plant_leaf": False,
            "leaf_confidence": 0.0,
            "rejection_reason": f"Leaf validation model unavailable: {exc}",
            "message": "Plant leaf validator weights could not be loaded.",
            "image_quality": {
                "width": width,
                "height": height,
                "gray_std": round(gray_std, 2),
                "mean_brightness": round(mean_brightness, 4),
                "sharpness_laplacian_var": round(laplacian_var, 2),
                "green_ratio": round(green_ratio, 4),
                "leaf_tone_ratio": round(leaf_tone_ratio, 4),
            },
            "quality_warnings": quality_warnings,
        }

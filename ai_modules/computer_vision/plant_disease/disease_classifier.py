"""Dedicated 38-class PlantVillage plant disease classification pipeline."""

from __future__ import annotations

from functools import lru_cache
import logging
from pathlib import Path
from typing import Any, Dict, List, Union

from ai_modules.computer_vision.image_processing.preprocessor import _open_image
from ai_modules.computer_vision.plant_disease.leaf_validator import (
    DEFAULT_PRETRAINED_DIR,
    validate_plant_leaf,
)
from ai_modules.computer_vision.plant_disease.recommendations import (
    PLANTVILLAGE_CLASS_MAP,
    get_disease_recommendations,
    parse_plant_disease_label,
)

logger = logging.getLogger(__name__)

DEFAULT_PLANT_MODEL_SUBDIR = "plant_disease_mobilenet_v2"
DEFAULT_HF_MODEL_ID = "linkanjarad/mobilenet_v2_1.0_224-plant-disease-identification"
CALIBRATED_CONFIDENCE_THRESHOLD = 0.60
LOW_CONFIDENCE_THRESHOLD = 0.40

SUPPORTED_PLANT_DISEASE_CLASSES: List[Dict[str, Any]] = [
    {"raw_label": label, **meta}
    for label, meta in PLANTVILLAGE_CLASS_MAP.items()
]


def get_supported_plant_classes() -> List[Dict[str, Any]]:
    """Return all 38 supported PlantVillage crop & disease classes."""
    return list(SUPPORTED_PLANT_DISEASE_CLASSES)


@lru_cache(maxsize=2)
def _load_plant_disease_model(model_source: str):
    import torch
    from torchvision import transforms
    from transformers import AutoModelForImageClassification

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = AutoModelForImageClassification.from_pretrained(model_source)
    model.to(device)
    model.eval()

    # Exact preprocessing matching PlantVillage MobileNetV2 training configuration
    preprocess_tf = transforms.Compose(
        [
            transforms.Resize(256, interpolation=transforms.InterpolationMode.BILINEAR),
            transforms.CenterCrop(224),
            transforms.ToTensor(),
            transforms.Normalize(mean=[0.5, 0.5, 0.5], std=[0.5, 0.5, 0.5]),
        ]
    )
    id2label = {int(k): str(v) for k, v in model.config.id2label.items()}
    return model, preprocess_tf, id2label, torch, device


def _resolve_model_source(weights_dir: Union[str, Path]) -> str:
    local_dir = Path(weights_dir) / DEFAULT_PLANT_MODEL_SUBDIR
    if (local_dir / "config.json").exists():
        return str(local_dir)
    default_local = DEFAULT_PRETRAINED_DIR / DEFAULT_PLANT_MODEL_SUBDIR
    if (default_local / "config.json").exists():
        return str(default_local)
    return DEFAULT_HF_MODEL_ID


def classify_plant_disease(
    source: Union[str, Path, bytes],
    top_k: int = 5,
    confidence_threshold: float = CALIBRATED_CONFIDENCE_THRESHOLD,
    weights_dir: Union[str, Path] = DEFAULT_PRETRAINED_DIR,
) -> Dict[str, Any]:
    """Validate leaf presence and classify crop & plant disease using PlantVillage MobileNetV2."""
    if top_k < 1 or top_k > 10:
        raise ValueError("top_k must be between 1 and 10.")
    if not 0.10 <= confidence_threshold <= 0.99:
        raise ValueError("confidence_threshold must be between 0.10 and 0.99.")

    pil_img = _open_image(source).convert("RGB")
    leaf_check = validate_plant_leaf(source=source, weights_dir=weights_dir)

    if leaf_check.get("status") == "model_unavailable":
        return {
            "status": "pretrained_model_required",
            "model": "plantvillage:mobilenet_v2_38cls",
            "is_plant_leaf": False,
            "leaf_validation": leaf_check,
            "plant_species": None,
            "disease_name": None,
            "is_healthy": None,
            "confidence": None,
            "confidence_band": None,
            "calibrated_threshold": confidence_threshold,
            "predictions": [],
            "recommendations": None,
            "message": leaf_check["message"],
            "requirements": [leaf_check.get("rejection_reason") or "Leaf validator unavailable."],
        }

    if not leaf_check["is_plant_leaf"]:
        return {
            "status": "no_leaf_detected",
            "model": "plantvillage:mobilenet_v2_38cls",
            "is_plant_leaf": False,
            "leaf_validation": leaf_check,
            "plant_species": None,
            "disease_name": None,
            "is_healthy": None,
            "confidence": None,
            "confidence_band": None,
            "calibrated_threshold": confidence_threshold,
            "predictions": [],
            "recommendations": None,
            "message": "No supported plant leaf detected. Please upload a clear plant leaf image.",
            "requirements": [],
        }

    model_source = _resolve_model_source(weights_dir)
    try:
        model, preprocess_tf, id2label, torch, device = _load_plant_disease_model(model_source)
        batch = preprocess_tf(pil_img).unsqueeze(0).to(device)
        with torch.no_grad():
            logits = model(batch).logits[0]
            probs = torch.softmax(logits, dim=0)
            k = min(top_k, len(id2label))
            top_probs, top_idxs = torch.topk(probs, k=k)
    except Exception as exc:
        logger.error("Plant disease classifier failed to load/run (%s): %s", model_source, exc)
        return {
            "status": "pretrained_model_required",
            "model": "plantvillage:mobilenet_v2_38cls",
            "is_plant_leaf": True,
            "leaf_validation": leaf_check,
            "plant_species": None,
            "disease_name": None,
            "is_healthy": None,
            "confidence": None,
            "confidence_band": None,
            "calibrated_threshold": confidence_threshold,
            "predictions": [],
            "recommendations": None,
            "message": "Plant disease classification weights could not be loaded.",
            "requirements": [
                f"Model loading/inference failed ({exc}).",
                f"Ensure '{DEFAULT_PLANT_MODEL_SUBDIR}' exists in {weights_dir} or HuggingFace cache is reachable.",
            ],
        }

    predictions: List[Dict[str, Any]] = []
    for rank_idx, (prob_val, cls_idx_val) in enumerate(zip(top_probs.tolist(), top_idxs.tolist()), start=1):
        raw_lbl = id2label.get(int(cls_idx_val), f"class_{cls_idx_val}")
        parsed = parse_plant_disease_label(raw_lbl)
        predictions.append(
            {
                "rank": rank_idx,
                "class_id": int(cls_idx_val),
                "raw_label": raw_lbl,
                "plant_species": parsed["plant_species"],
                "disease_name": parsed["disease_name"],
                "is_healthy": parsed["is_healthy"],
                "confidence": round(float(prob_val), 4),
            }
        )

    top_pred = predictions[0]
    top_conf = float(top_pred["confidence"])

    if top_conf < confidence_threshold:
        band = "low" if top_conf >= LOW_CONFIDENCE_THRESHOLD else "very_low"
        return {
            "status": "uncertain",
            "model": "plantvillage:mobilenet_v2_38cls",
            "model_source": Path(model_source).name if Path(model_source).exists() else model_source,
            "is_plant_leaf": True,
            "leaf_validation": leaf_check,
            "plant_species": None,
            "disease_name": None,
            "is_healthy": None,
            "confidence": top_conf,
            "confidence_band": band,
            "calibrated_threshold": confidence_threshold,
            "predictions": predictions,
            "recommendations": None,
            "message": (
                f"Uncertain prediction ({round(top_conf * 100, 1)}% confidence is below the "
                f"{round(confidence_threshold * 100)}% calibrated reliability threshold). "
                "Please upload a clearer, well-lit close-up of a single supported leaf."
            ),
            "requirements": [],
        }

    confidence_band = "high" if top_conf >= 0.85 else "moderate"
    recs = get_disease_recommendations(
        plant_species=top_pred["plant_species"],
        disease_name=top_pred["disease_name"],
        is_healthy=top_pred["is_healthy"],
    )

    return {
        "status": "completed",
        "model": "plantvillage:mobilenet_v2_38cls",
        "model_source": Path(model_source).name if Path(model_source).exists() else model_source,
        "is_plant_leaf": True,
        "leaf_validation": leaf_check,
        "plant_species": top_pred["plant_species"],
        "disease_name": top_pred["disease_name"],
        "is_healthy": top_pred["is_healthy"],
        "raw_label": top_pred["raw_label"],
        "confidence": top_conf,
        "confidence_band": confidence_band,
        "calibrated_threshold": confidence_threshold,
        "predictions": predictions,
        "recommendations": recs,
        "message": (
            f"Identified {top_pred['plant_species']} — {top_pred['disease_name']} "
            f"({round(top_conf * 100, 1)}% confidence)."
        ),
        "requirements": [],
    }

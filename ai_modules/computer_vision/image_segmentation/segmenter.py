"""Pretrained Torchvision DeepLabV3 semantic image segmentation."""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Union

import numpy as np

from ai_modules.computer_vision.image_processing.preprocessor import (
    _open_image,
    image_array_to_base64_png,
)

VOC_PALETTE = np.array(
    [
        [0, 0, 0], [128, 0, 0], [0, 128, 0], [128, 128, 0], [0, 0, 128],
        [128, 0, 128], [0, 128, 128], [128, 128, 128], [64, 0, 0], [192, 0, 0],
        [64, 128, 0], [192, 128, 0], [64, 0, 128], [192, 0, 128], [64, 128, 128],
        [192, 128, 128], [0, 64, 0], [128, 64, 0], [0, 192, 0], [128, 192, 0],
        [0, 64, 128],
    ],
    dtype=np.uint8,
)


@lru_cache(maxsize=1)
def _load_deeplabv3():
    import torch
    from torchvision.models.segmentation import (
        DeepLabV3_MobileNet_V3_Large_Weights,
        deeplabv3_mobilenet_v3_large,
    )

    weights = DeepLabV3_MobileNet_V3_Large_Weights.DEFAULT
    model = deeplabv3_mobilenet_v3_large(weights=weights)
    model.eval()
    return model, weights, torch


def segment_image_semantic(
    source: Union[str, Path, bytes],
) -> Dict[str, Any]:
    """Run semantic segmentation using DeepLabV3-MobileNetV3 and return overlay + region stats."""
    pil_img = _open_image(source).convert("RGB")
    orig_rgb = np.asarray(pil_img, dtype=np.uint8)

    try:
        model, weights, torch = _load_deeplabv3()
        preprocess_tf = weights.transforms()
        batch = preprocess_tf(pil_img).unsqueeze(0)

        with torch.no_grad():
            output = model(batch)["out"][0]
            pred_mask = output.argmax(0).cpu().numpy()
    except Exception as exc:
        return {
            "status": "pretrained_model_required",
            "model": "torchvision:deeplabv3_mobilenet_v3_large",
            "regions": [],
            "summary": "Semantic segmentation weights could not be loaded; no predictions were fabricated.",
            "segmentation_overlay_base64_png": None,
            "requirements": [
                f"Semantic segmentation model failed to load or run ({exc}).",
                "Ensure Torchvision DeepLabV3 weights are cached or downloadable.",
            ],
        }

    # Resize mask back to original image dimensions for crisp overlay
    import cv2

    h, w = orig_rgb.shape[:2]
    mask_resized = cv2.resize(pred_mask.astype(np.uint8), (w, h), interpolation=cv2.INTER_NEAREST)
    color_mask = VOC_PALETTE[np.clip(mask_resized, 0, len(VOC_PALETTE) - 1)]
    blended = cv2.addWeighted(orig_rgb, 0.55, color_mask, 0.45, 0)

    categories = weights.meta.get("categories", [f"class_{i}" for i in range(21)])
    total_pixels = int(mask_resized.size)
    unique_ids, counts = np.unique(mask_resized, return_counts=True)

    regions: List[Dict[str, Any]] = []
    for cls_id, px_count in zip(unique_ids.tolist(), counts.tolist()):
        label = categories[cls_id] if cls_id < len(categories) else f"class_{cls_id}"
        regions.append(
            {
                "class_id": int(cls_id),
                "label": label,
                "pixel_count": int(px_count),
                "coverage_percentage": round((px_count / max(total_pixels, 1)) * 100.0, 2),
            }
        )
    regions.sort(key=lambda r: r["coverage_percentage"], reverse=True)

    foreground_regions = [r for r in regions if r["label"] != "background"]
    if foreground_regions:
        summary = (
            f"Detected {len(foreground_regions)} foreground semantic region(s): "
            + ", ".join(f"{r['label']} ({r['coverage_percentage']}%)" for r in foreground_regions[:5])
            + "."
        )
    else:
        summary = "No foreground Pascal VOC object classes exceeded background threshold in this image."

    return {
        "status": "completed",
        "model": "torchvision:deeplabv3_mobilenet_v3_large",
        "regions": regions,
        "summary": summary,
        "segmentation_overlay_base64_png": image_array_to_base64_png(blended),
    }

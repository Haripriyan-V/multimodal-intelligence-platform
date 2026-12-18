"""Pretrained YOLO object detection with OpenCV bounding-box annotation."""

from __future__ import annotations

from collections import Counter
from functools import lru_cache
from pathlib import Path
from typing import Any, Dict, List, Union

import numpy as np

from ai_modules.computer_vision.image_processing.preprocessor import (
    _open_image,
    image_array_to_base64_png,
)


@lru_cache(maxsize=2)
def _load_yolo_model(weights_path: str):
    from ultralytics import YOLO

    return YOLO(weights_path)


def detect_objects_yolo(
    source: Union[str, Path, bytes],
    confidence_threshold: float = 0.25,
    weights_dir: Union[str, Path] = "models/pretrained",
    model_name: str = "yolov8n.pt",
) -> Dict[str, Any]:
    """Run pretrained YOLOv8 object detection and return boxes + annotated base64 image."""
    if not 0.05 <= confidence_threshold <= 0.95:
        raise ValueError("confidence_threshold must be between 0.05 and 0.95.")

    import cv2

    pil_img = _open_image(source).convert("RGB")
    rgb = np.asarray(pil_img, dtype=np.uint8)

    weights_folder = Path(weights_dir)
    weights_folder.mkdir(parents=True, exist_ok=True)
    target_weights = weights_folder / model_name
    weights_arg = str(target_weights) if target_weights.exists() else model_name

    try:
        model = _load_yolo_model(weights_arg)
        # If Ultralytics downloaded to current working dir, move or keep accessible under models/pretrained
        cwd_weights = Path(model_name)
        if cwd_weights.exists() and not target_weights.exists():
            try:
                cwd_weights.replace(target_weights)
            except Exception:
                pass
        results = model.predict(source=rgb, conf=confidence_threshold, verbose=False)
    except Exception as exc:
        return {
            "status": "pretrained_model_required",
            "model": f"ultralytics:{model_name}",
            "confidence_threshold": confidence_threshold,
            "detection_count": 0,
            "class_counts": {},
            "detections": [],
            "annotated_image_base64_png": None,
            "requirements": [
                f"YOLO model '{model_name}' failed to load or execute ({exc}).",
                f"Ensure 'ultralytics' is installed and '{model_name}' is available in {weights_folder}.",
            ],
        }

    annotated = rgb.copy()
    detections: List[Dict[str, Any]] = []
    class_counts: Counter[str] = Counter()

    if results and len(results) > 0:
        res = results[0]
        names = res.names or {}
        boxes = res.boxes
        if boxes is not None and len(boxes) > 0:
            for box in boxes:
                xyxy = [round(float(v), 1) for v in box.xyxy[0].tolist()]
                conf = round(float(box.conf[0].item()), 4)
                cls_id = int(box.cls[0].item())
                label = str(names.get(cls_id, cls_id))
                class_counts[label] += 1
                detections.append(
                    {
                        "label": label,
                        "confidence": conf,
                        "bbox_xyxy": xyxy,
                    }
                )
                x1, y1, x2, y2 = [int(round(v)) for v in xyxy]
                cv2.rectangle(annotated, (x1, y1), (x2, y2), (9, 105, 218), 2)
                caption = f"{label} {conf:.2f}"
                cv2.putText(
                    annotated,
                    caption,
                    (x1, max(16, y1 - 6)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (9, 105, 218),
                    2,
                )

    return {
        "status": "completed",
        "model": f"ultralytics:{model_name}",
        "confidence_threshold": confidence_threshold,
        "detection_count": len(detections),
        "class_counts": dict(class_counts),
        "detections": detections,
        "annotated_image_base64_png": image_array_to_base64_png(annotated),
    }

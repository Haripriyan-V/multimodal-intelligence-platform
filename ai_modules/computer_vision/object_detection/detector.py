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


def detect_objects_yolo_array(
    rgb: np.ndarray,
    confidence_threshold: float = 0.25,
    weights_dir: Union[str, Path] = "models/pretrained",
    model_name: str = "yolov8n.pt",
) -> Dict[str, Any]:
    """Run pretrained YOLOv8 object detection directly on an RGB uint8 NumPy array."""
    if not 0.05 <= confidence_threshold <= 0.95:
        raise ValueError("confidence_threshold must be between 0.05 and 0.95.")

    import cv2

    weights_folder = Path(weights_dir)
    weights_folder.mkdir(parents=True, exist_ok=True)
    target_weights = weights_folder / model_name
    weights_arg = str(target_weights) if target_weights.exists() else model_name

    try:
        model = _load_yolo_model(weights_arg)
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
            "task_domain": "generic_coco_objects",
            "model": f"ultralytics:{model_name}",
            "confidence_threshold": confidence_threshold,
            "detection_count": 0,
            "class_counts": {},
            "detections": [],
            "annotated_image_base64_png": None,
            "message": "Object detection model could not be loaded.",
            "disclaimer": "Generic COCO object detector; does not identify plant diseases.",
            "requirements": [
                f"YOLO model '{model_name}' failed to load or execute ({exc}).",
                f"Ensure 'ultralytics' is installed and '{model_name}' is available in {weights_folder}.",
            ],
        }

    annotated = rgb.copy()
    h_img, w_img = annotated.shape[:2]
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
                x1 = max(0, min(w_img - 1, x1))
                y1 = max(0, min(h_img - 1, y1))
                x2 = max(0, min(w_img - 1, x2))
                y2 = max(0, min(h_img - 1, y2))

                box_color = (234, 88, 12)
                cv2.rectangle(annotated, (x1, y1), (x2, y2), box_color, 2)
                caption = f"{label} {conf * 100:.0f}%"
                (tw, th), _ = cv2.getTextSize(caption, cv2.FONT_HERSHEY_SIMPLEX, 0.5, 1)
                lbl_y1 = max(0, y1 - th - 8)
                lbl_y2 = max(th + 8, y1)
                cv2.rectangle(annotated, (x1, lbl_y1), (min(w_img - 1, x1 + tw + 8), lbl_y2), box_color, -1)
                cv2.putText(
                    annotated,
                    caption,
                    (x1 + 4, lbl_y2 - 4),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.5,
                    (255, 255, 255),
                    1,
                    cv2.LINE_AA,
                )

    message = (
        f"Detected {len(detections)} generic COCO object(s)."
        if detections
        else f"No COCO object classes exceeded the {round(confidence_threshold * 100)}% confidence threshold."
    )

    return {
        "status": "completed",
        "task_domain": "generic_coco_objects",
        "model": f"ultralytics:{model_name}",
        "confidence_threshold": confidence_threshold,
        "detection_count": len(detections),
        "class_counts": dict(class_counts),
        "detections": detections,
        "annotated_image_base64_png": image_array_to_base64_png(annotated),
        "message": message,
        "disclaimer": "Generic COCO object detector (80 everyday object classes); does not diagnose plant diseases.",
    }


def detect_objects_yolo(
    source: Union[str, Path, bytes],
    confidence_threshold: float = 0.25,
    weights_dir: Union[str, Path] = "models/pretrained",
    model_name: str = "yolov8n.pt",
) -> Dict[str, Any]:
    """Run pretrained YOLOv8 object detection and return boxes + annotated base64 image."""
    pil_img = _open_image(source).convert("RGB")
    rgb = np.asarray(pil_img, dtype=np.uint8)
    return detect_objects_yolo_array(
        rgb=rgb,
        confidence_threshold=confidence_threshold,
        weights_dir=weights_dir,
        model_name=model_name,
    )

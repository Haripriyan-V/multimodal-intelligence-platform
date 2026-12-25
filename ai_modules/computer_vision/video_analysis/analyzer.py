"""Bounded video upload validation, frame sampling, and memory-safe frame analysis."""

from __future__ import annotations

from collections import Counter
from pathlib import Path
import tempfile
from typing import Any, Dict, List, Union

import numpy as np

from ai_modules.computer_vision.image_processing.preprocessor import image_array_to_base64_png
from ai_modules.computer_vision.object_detection.detector import detect_objects_yolo_array

SUPPORTED_VIDEO_EXTENSIONS = {".mp4", ".avi", ".mov", ".webm", ".mkv"}
DEFAULT_MAX_VIDEO_BYTES = 40 * 1024 * 1024
MAX_ANALYSIS_FRAME_DIM = 1280


def _resize_bounded(rgb: np.ndarray, max_dim: int = MAX_ANALYSIS_FRAME_DIM) -> np.ndarray:
    import cv2

    h, w = rgb.shape[:2]
    if max(h, w) <= max_dim:
        return rgb
    scale = max_dim / float(max(h, w))
    return cv2.resize(rgb, (int(round(w * scale)), int(round(h * scale))), interpolation=cv2.INTER_AREA)


def analyze_video_frames(
    source: Union[str, Path, bytes],
    filename: str = "video.mp4",
    max_frames: int = 6,
    run_object_detection: bool = True,
    confidence_threshold: float = 0.25,
    weights_dir: Union[str, Path] = "models/pretrained",
    max_bytes: int = DEFAULT_MAX_VIDEO_BYTES,
) -> Dict[str, Any]:
    """Validate a video, sample bounded frames, and run memory-safe frame-level stats & object detection."""
    if max_frames < 1 or max_frames > 12:
        raise ValueError("max_frames must be between 1 and 12 to bound CPU execution.")

    import cv2

    temp_file = None
    try:
        if isinstance(source, bytes):
            if not source:
                raise ValueError("Uploaded video payload is empty.")
            if len(source) > max_bytes:
                raise ValueError(f"Video exceeds {round(max_bytes / (1024 * 1024), 1)} MB maximum upload limit.")
            suffix = Path(filename).suffix.lower() or ".mp4"
            if suffix not in SUPPORTED_VIDEO_EXTENSIONS:
                raise ValueError(
                    f"Unsupported video format '{suffix}'. Supported: {sorted(SUPPORTED_VIDEO_EXTENSIONS)}"
                )
            temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=suffix)
            temp_file.write(source)
            temp_file.close()
            video_path = Path(temp_file.name)
        else:
            video_path = Path(source)
            if not video_path.exists() or not video_path.is_file():
                raise FileNotFoundError(f"Video file not found: {video_path}")
            if video_path.suffix.lower() not in SUPPORTED_VIDEO_EXTENSIONS:
                raise ValueError(
                    f"Unsupported video format '{video_path.suffix}'. Supported: {sorted(SUPPORTED_VIDEO_EXTENSIONS)}"
                )
            if video_path.stat().st_size > max_bytes:
                raise ValueError(f"Video exceeds {round(max_bytes / (1024 * 1024), 1)} MB maximum upload limit.")

        cap = cv2.VideoCapture(str(video_path))
        if not cap.isOpened():
            raise ValueError("Unable to open or decode video stream.")

        analyzed_frames: List[Dict[str, Any]] = []
        aggregate_objects: Counter[str] = Counter()
        detection_errors: List[str] = []

        try:
            total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
            fps = float(cap.get(cv2.CAP_PROP_FPS) or 0.0)
            width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

            if total_frames <= 0:
                frame_pairs: List[tuple[int, np.ndarray]] = []
                idx = 0
                while len(frame_pairs) < max_frames and idx < max_frames * 15:
                    ok, frame = cap.read()
                    if not ok or frame is None:
                        break
                    if idx % 10 == 0:
                        frame_pairs.append((idx, _resize_bounded(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))))
                    idx += 1
                total_frames = idx
            else:
                sample_count = min(max_frames, total_frames)
                indices = sorted(set(np.linspace(0, total_frames - 1, num=sample_count, dtype=int).tolist()))
                frame_pairs = []
                for idx in indices:
                    cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
                    ok, frame = cap.read()
                    if ok and frame is not None:
                        frame_pairs.append((idx, _resize_bounded(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))))
        finally:
            cap.release()

        if not frame_pairs:
            raise ValueError("No readable video frames could be extracted.")

        duration_sec = round(total_frames / fps, 2) if fps > 0 else None

        for frame_idx, frame_rgb in frame_pairs:
            gray = cv2.cvtColor(frame_rgb, cv2.COLOR_RGB2GRAY)
            brightness = round(float(np.mean(gray) / 255.0), 4)
            sharpness = round(float(cv2.Laplacian(gray, cv2.CV_64F).var()), 2)

            frame_detections: List[Dict[str, Any]] = []
            preview_b64 = ""

            if run_object_detection:
                try:
                    det = detect_objects_yolo_array(
                        rgb=frame_rgb,
                        confidence_threshold=confidence_threshold,
                        weights_dir=weights_dir,
                    )
                    if det.get("status") == "completed":
                        frame_detections = det["detections"]
                        preview_b64 = det["annotated_image_base64_png"] or image_array_to_base64_png(frame_rgb)
                        for d in frame_detections:
                            aggregate_objects[d["label"]] += 1
                    else:
                        preview_b64 = image_array_to_base64_png(frame_rgb)
                        for req in det.get("requirements", []):
                            detection_errors.append(req)
                except Exception as exc:
                    preview_b64 = image_array_to_base64_png(frame_rgb)
                    detection_errors.append(str(exc))
            else:
                preview_b64 = image_array_to_base64_png(frame_rgb)

            analyzed_frames.append(
                {
                    "frame_index": int(frame_idx),
                    "timestamp_sec": round(frame_idx / fps, 2) if fps > 0 else None,
                    "mean_brightness": brightness,
                    "sharpness_laplacian_var": sharpness,
                    "detection_count": len(frame_detections),
                    "detections": frame_detections,
                    "frame_base64_png": preview_b64,
                }
            )

        return {
            "status": "completed",
            "video_metadata": {
                "filename": Path(filename).name,
                "width": width,
                "height": height,
                "fps": round(fps, 2),
                "total_frames": total_frames,
                "duration_seconds": duration_sec,
                "sampled_frames": len(analyzed_frames),
            },
            "aggregate_object_counts": dict(aggregate_objects),
            "frames": analyzed_frames,
            "detection_warnings": list(set(detection_errors))[:3],
            "summary": (
                f"Sampled {len(analyzed_frames)} frame(s) from {total_frames} total frames "
                f"({width}x{height}). "
                + (
                    f"Detected objects across frames: {dict(aggregate_objects)}."
                    if aggregate_objects
                    else "No objects exceeded confidence threshold across sampled frames."
                )
            ),
        }
    finally:
        if temp_file is not None:
            Path(temp_file.name).unlink(missing_ok=True)

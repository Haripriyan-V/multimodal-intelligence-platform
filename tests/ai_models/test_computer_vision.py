"""Tests for Phase 4 Computer Vision module: OpenCV, Torchvision, YOLO, Segmentation, Video."""

import base64
import io
from pathlib import Path

import numpy as np
from PIL import Image
import pytest

from ai_modules.computer_vision import (
    analyze_video_frames,
    apply_image_processing,
    classify_image_extensible,
    classify_image_pretrained,
    detect_objects_yolo,
    extract_image_features,
    preprocess_image,
    segment_image_semantic,
)


def _sample_image_bytes(width: int = 160, height: int = 120) -> bytes:
    img = Image.new("RGB", (width, height), color=(50, 120, 210))
    # Add a contrasting rectangle so edges/features exist
    arr = np.asarray(img, dtype=np.uint8).copy()
    arr[25:95, 40:120] = [230, 180, 40]
    out = Image.fromarray(arr)
    buf = io.BytesIO()
    out.save(buf, format="PNG")
    return buf.getvalue()


def _sample_video_bytes(num_frames: int = 8) -> bytes:
    import cv2

    with io.BytesIO() as _:
        import tempfile

        tmp = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4")
        tmp.close()
        path = Path(tmp.name)
        try:
            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(str(path), fourcc, 4.0, (160, 120))
            for i in range(num_frames):
                frame = np.zeros((120, 160, 3), dtype=np.uint8)
                frame[:, :] = (20 * i % 255, 100, 180)
                cv2.rectangle(frame, (20 + i * 5, 20), (80 + i * 5, 90), (255, 255, 255), -1)
                writer.write(frame)
            writer.release()
            return path.read_bytes()
        finally:
            path.unlink(missing_ok=True)


def test_opencv_image_processing_operations():
    img_bytes = _sample_image_bytes()
    tensor, meta = preprocess_image(img_bytes, target_size=(128, 128), normalize=True)
    assert tensor.shape == (128, 128, 3)
    assert meta["original_width"] == 160

    for op in (
        "enhance_clahe",
        "denoise",
        "contrast_stretch",
        "color_correction",
        "sharpen",
        "canny_edges",
        "gaussian_blur",
        "grayscale",
        "rotate_90",
        "flip_horizontal",
    ):
        res = apply_image_processing(img_bytes, operation=op)
        assert res["operation"] == op
        assert base64.b64decode(res["original_image_base64_png"])[:4] == b"\x89PNG"
        raw = base64.b64decode(res["processed_image_base64_png"])
        assert raw[:4] == b"\x89PNG"

    with pytest.raises(ValueError, match="Unsupported operation"):
        apply_image_processing(img_bytes, operation="invalid_op")


def test_pretrained_classification_features_segmentation_and_yolo(tmp_path: Path):
    img_bytes = _sample_image_bytes(224, 224)

    # Custom empty weights dir should preserve honest pretrained_model_required behavior
    honest = classify_image_extensible(img_bytes, pretrained_weights_dir=tmp_path)
    assert honest["status"] == "pretrained_model_required"

    # Pretrained MobileNetV3 classification
    cls_res = classify_image_pretrained(img_bytes, top_k=3)
    assert cls_res["status"] == "completed"
    assert len(cls_res["predictions"]) == 3
    assert 0.0 <= cls_res["predictions"][0]["confidence"] <= 1.0

    # CNN feature extraction
    feats = extract_image_features(img_bytes)
    assert feats["embedding_dim"] == 576
    assert feats["l2_norm"] > 0

    # DeepLabV3 semantic segmentation
    seg = segment_image_semantic(img_bytes)
    assert seg["status"] == "completed"
    assert len(seg["regions"]) >= 1
    assert base64.b64decode(seg["segmentation_overlay_base64_png"])[:4] == b"\x89PNG"

    # YOLOv8 object detection
    det = detect_objects_yolo(img_bytes, confidence_threshold=0.25, weights_dir=Path("models/pretrained"))
    assert det["status"] == "completed"
    assert base64.b64decode(det["annotated_image_base64_png"])[:4] == b"\x89PNG"


def test_video_analysis_bounded_frames():
    video_bytes = _sample_video_bytes(num_frames=8)
    res = analyze_video_frames(
        source=video_bytes,
        filename="sample_test.mp4",
        max_frames=3,
        run_object_detection=True,
        weights_dir=Path("models/pretrained"),
    )
    assert res["status"] == "completed"
    assert res["video_metadata"]["sampled_frames"] == 3
    assert len(res["frames"]) == 3
    assert base64.b64decode(res["frames"][0]["frame_base64_png"])[:4] == b"\x89PNG"

    with pytest.raises(ValueError, match="Unsupported video format"):
        analyze_video_frames(source=b"123", filename="bad.txt")


def test_cv_graceful_missing_weights_and_invalid_inputs(monkeypatch):
    img_bytes = _sample_image_bytes(128, 128)

    with pytest.raises(ValueError, match="Invalid or unreadable image"):
        preprocess_image(b"not-an-image")

    with pytest.raises(ValueError, match="maximum upload limit"):
        analyze_video_frames(source=b"x" * 2048, filename="clip.mp4", max_bytes=1024)

    def _boom(*args, **kwargs):
        raise RuntimeError("offline cache miss")

    monkeypatch.setattr("ai_modules.computer_vision.object_detection.detector._load_yolo_model", _boom)
    monkeypatch.setattr("ai_modules.computer_vision.image_segmentation.segmenter._load_deeplabv3", _boom)

    det_fail = detect_objects_yolo(img_bytes)
    assert det_fail["status"] == "pretrained_model_required"
    assert det_fail["detections"] == []

    seg_fail = segment_image_semantic(img_bytes)
    assert seg_fail["status"] == "pretrained_model_required"
    assert seg_fail["regions"] == []

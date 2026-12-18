"""Image loading, OpenCV filtering/enhancement, transformations, and tensor preprocessing."""

from __future__ import annotations

import base64
import io
from pathlib import Path
from typing import Any, Dict, Optional, Tuple, Union

import numpy as np
from PIL import Image, UnidentifiedImageError

SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}
SUPPORTED_CV_OPERATIONS = (
    "original",
    "resize",
    "normalize",
    "grayscale",
    "gaussian_blur",
    "canny_edges",
    "enhance_clahe",
    "sharpen",
    "rotate_90",
    "flip_horizontal",
)


def _open_image(source: Union[str, Path, bytes]) -> Image.Image:
    try:
        if isinstance(source, bytes):
            if not source:
                raise ValueError("Image byte payload is empty.")
            img = Image.open(io.BytesIO(source))
        else:
            path = Path(source)
            if not path.exists() or not path.is_file():
                raise FileNotFoundError(f"Image file not found: {path}")
            if path.suffix.lower() not in SUPPORTED_IMAGE_EXTENSIONS:
                raise ValueError(
                    f"Unsupported image extension '{path.suffix}'. Supported: {sorted(SUPPORTED_IMAGE_EXTENSIONS)}"
                )
            img = Image.open(path)
        img.load()
        return img
    except (FileNotFoundError, ValueError):
        raise
    except UnidentifiedImageError as exc:
        raise ValueError(f"Invalid or unreadable image file: {exc}") from exc


def image_array_to_base64_png(rgb_or_gray: np.ndarray) -> str:
    """Encode an RGB or grayscale uint8 NumPy array into base64 PNG."""
    arr = np.clip(rgb_or_gray, 0, 255).astype(np.uint8)
    img = Image.fromarray(arr)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def preprocess_image(
    source: Union[str, Path, bytes],
    target_size: Tuple[int, int] = (224, 224),
    normalize: bool = True,
) -> Tuple[np.ndarray, Dict[str, Any]]:
    """Convert an image to RGB, resize to target_size, and optionally normalize to [0, 1]."""
    if target_size[0] <= 0 or target_size[1] <= 0:
        raise ValueError("target_size dimensions must be positive.")

    img = _open_image(source)
    orig_width, orig_height = img.size
    orig_mode = img.mode
    orig_format = img.format or "UNKNOWN"

    rgb_img = img.convert("RGB")
    resized = rgb_img.resize(target_size, Image.Resampling.BILINEAR)
    arr = np.asarray(resized, dtype=np.float32)

    if normalize:
        arr = arr / 255.0

    gray = np.mean(arr, axis=2)
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    edge_density = float(np.mean(gx + gy))

    metadata: Dict[str, Any] = {
        "original_width": int(orig_width),
        "original_height": int(orig_height),
        "original_mode": orig_mode,
        "format": orig_format,
        "aspect_ratio": round(orig_width / max(orig_height, 1), 4),
        "target_size": [int(target_size[0]), int(target_size[1])],
        "tensor_shape": list(arr.shape),
        "normalized": normalize,
        "channel_means_rgb": [round(float(x), 4) for x in np.mean(arr, axis=(0, 1))],
        "channel_stds_rgb": [round(float(x), 4) for x in np.std(arr, axis=(0, 1))],
        "mean_brightness": round(float(np.mean(gray)), 4),
        "edge_activity_score": round(edge_density, 4),
    }
    return arr, metadata


def apply_image_processing(
    source: Union[str, Path, bytes],
    operation: str = "enhance_clahe",
    target_size: Optional[Tuple[int, int]] = None,
) -> Dict[str, Any]:
    """Apply OpenCV image filtering, enhancement, or geometric transformations."""
    op = operation.strip().lower()
    if op not in SUPPORTED_CV_OPERATIONS:
        raise ValueError(
            f"Unsupported operation '{operation}'. Supported: {list(SUPPORTED_CV_OPERATIONS)}"
        )

    import cv2

    pil_img = _open_image(source).convert("RGB")
    rgb = np.asarray(pil_img, dtype=np.uint8)
    _, base_meta = preprocess_image(source, target_size=target_size or (224, 224), normalize=True)

    if target_size is not None:
        rgb_work = cv2.resize(rgb, target_size, interpolation=cv2.INTER_AREA)
    else:
        rgb_work = rgb.copy()

    if op == "original":
        processed = rgb_work
    elif op == "resize":
        size = target_size or (224, 224)
        processed = cv2.resize(rgb, size, interpolation=cv2.INTER_AREA)
    elif op == "normalize":
        norm = cv2.normalize(rgb_work, None, alpha=0, beta=255, norm_type=cv2.NORM_MINMAX)
        processed = norm
    elif op == "grayscale":
        gray = cv2.cvtColor(rgb_work, cv2.COLOR_RGB2GRAY)
        processed = cv2.cvtColor(gray, cv2.COLOR_GRAY2RGB)
    elif op == "gaussian_blur":
        processed = cv2.GaussianBlur(rgb_work, (7, 7), 0)
    elif op == "canny_edges":
        gray = cv2.cvtColor(rgb_work, cv2.COLOR_RGB2GRAY)
        edges = cv2.Canny(gray, 80, 180)
        processed = cv2.cvtColor(edges, cv2.COLOR_GRAY2RGB)
    elif op == "enhance_clahe":
        lab = cv2.cvtColor(rgb_work, cv2.COLOR_RGB2LAB)
        l_chan, a_chan, b_chan = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.5, tileGridSize=(8, 8))
        cl = clahe.apply(l_chan)
        merged = cv2.merge((cl, a_chan, b_chan))
        processed = cv2.cvtColor(merged, cv2.COLOR_LAB2RGB)
    elif op == "sharpen":
        kernel = np.array([[0, -1, 0], [-1, 5, -1], [0, -1, 0]], dtype=np.float32)
        processed = cv2.filter2D(rgb_work, -1, kernel)
    elif op == "rotate_90":
        processed = cv2.rotate(rgb_work, cv2.ROTATE_90_CLOCKWISE)
    else:  # flip_horizontal
        processed = cv2.flip(rgb_work, 1)

    return {
        "operation": op,
        "processed_shape": list(processed.shape),
        "metadata": base_meta,
        "original_image_base64_png": image_array_to_base64_png(rgb),
        "processed_image_base64_png": image_array_to_base64_png(processed),
    }

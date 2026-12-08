"""Image loading, resizing, normalization, and visual statistics extraction."""

from __future__ import annotations

import io
from pathlib import Path
from typing import Any, Dict, Tuple, Union

import numpy as np
from PIL import Image, UnidentifiedImageError

SUPPORTED_IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}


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

    # Simple gradient magnitude proxy for visual texture / edge density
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

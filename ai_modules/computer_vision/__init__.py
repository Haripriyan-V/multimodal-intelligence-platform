"""Computer Vision module: OpenCV processing, Torchvision classification/segmentation, YOLO detection, and video analysis."""

from ai_modules.computer_vision.image_classification.classifier import (
    BaseImageClassifier,
    classify_image_extensible,
    classify_image_pretrained,
    extract_image_features,
)
from ai_modules.computer_vision.image_processing.preprocessor import (
    SUPPORTED_CV_OPERATIONS,
    SUPPORTED_IMAGE_EXTENSIONS,
    apply_image_processing,
    preprocess_image,
)
from ai_modules.computer_vision.image_segmentation.segmenter import segment_image_semantic
from ai_modules.computer_vision.object_detection.detector import detect_objects_yolo
from ai_modules.computer_vision.video_analysis.analyzer import (
    SUPPORTED_VIDEO_EXTENSIONS,
    analyze_video_frames,
)

__all__ = [
    "SUPPORTED_IMAGE_EXTENSIONS",
    "SUPPORTED_CV_OPERATIONS",
    "SUPPORTED_VIDEO_EXTENSIONS",
    "preprocess_image",
    "apply_image_processing",
    "BaseImageClassifier",
    "classify_image_extensible",
    "classify_image_pretrained",
    "extract_image_features",
    "detect_objects_yolo",
    "segment_image_semantic",
    "analyze_video_frames",
]

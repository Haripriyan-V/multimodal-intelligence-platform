"""Computer Vision module: OpenCV processing, plant disease classification, Torchvision segmentation, YOLO detection, and video analysis."""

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
from ai_modules.computer_vision.object_detection.detector import (
    detect_objects_yolo,
    detect_objects_yolo_array,
)
from ai_modules.computer_vision.plant_disease import (
    SUPPORTED_PLANT_DISEASE_CLASSES,
    classify_plant_disease,
    get_disease_recommendations,
    get_supported_plant_classes,
    validate_plant_leaf,
)
from ai_modules.computer_vision.video_analysis.analyzer import (
    SUPPORTED_VIDEO_EXTENSIONS,
    analyze_video_frames,
)

__all__ = [
    "SUPPORTED_IMAGE_EXTENSIONS",
    "SUPPORTED_CV_OPERATIONS",
    "SUPPORTED_VIDEO_EXTENSIONS",
    "SUPPORTED_PLANT_DISEASE_CLASSES",
    "preprocess_image",
    "apply_image_processing",
    "BaseImageClassifier",
    "classify_image_extensible",
    "classify_image_pretrained",
    "extract_image_features",
    "classify_plant_disease",
    "validate_plant_leaf",
    "get_disease_recommendations",
    "get_supported_plant_classes",
    "detect_objects_yolo",
    "detect_objects_yolo_array",
    "segment_image_semantic",
    "analyze_video_frames",
]

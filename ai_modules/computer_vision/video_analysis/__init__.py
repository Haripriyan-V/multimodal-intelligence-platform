"""Video analysis submodule."""

from ai_modules.computer_vision.video_analysis.analyzer import (
    SUPPORTED_VIDEO_EXTENSIONS,
    analyze_video_frames,
)

__all__ = ["SUPPORTED_VIDEO_EXTENSIONS", "analyze_video_frames"]

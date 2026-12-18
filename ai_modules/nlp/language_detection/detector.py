"""Lightweight deterministic language detection using script ranges and common stopwords."""

from __future__ import annotations

import re
from typing import Any, Dict

_LANGUAGE_MARKERS = {
    "en": {"the", "and", "is", "of", "in", "to", "for", "with", "that", "this", "are"},
    "es": {"el", "la", "de", "que", "y", "en", "los", "las", "por", "con", "para"},
    "fr": {"le", "la", "de", "et", "les", "des", "est", "dans", "pour", "avec", "une"},
    "de": {"der", "die", "das", "und", "ist", "ein", "eine", "mit", "für", "nicht", "auf"},
}


def detect_language(text: str) -> Dict[str, Any]:
    """Detect probable language using Unicode script checks and Latin stopword overlap."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input text must be a non-empty string.")

    sample = text.strip()
    if re.search(r"[\u0900-\u097F]", sample):
        return {"language": "hi", "name": "Hindi", "confidence": 0.9, "method": "heuristic:unicode_script"}
    if re.search(r"[\u0B80-\u0BFF]", sample):
        return {"language": "ta", "name": "Tamil", "confidence": 0.9, "method": "heuristic:unicode_script"}
    if re.search(r"[\u4E00-\u9FFF]", sample):
        return {"language": "zh", "name": "Chinese", "confidence": 0.9, "method": "heuristic:unicode_script"}
    if re.search(r"[\u0600-\u06FF]", sample):
        return {"language": "ar", "name": "Arabic", "confidence": 0.9, "method": "heuristic:unicode_script"}

    tokens = set(re.findall(r"[a-zA-ZÀ-ÿ]+", sample.lower()))
    scores = {lang: len(tokens & words) for lang, words in _LANGUAGE_MARKERS.items()}
    best_lang, best_hits = max(scores.items(), key=lambda kv: kv[1])
    names = {"en": "English", "es": "Spanish", "fr": "French", "de": "German"}

    if best_hits == 0:
        return {"language": "en", "name": "English (assumed)", "confidence": 0.5, "method": "heuristic:default"}

    total_hits = sum(scores.values())
    confidence = round(min(0.98, 0.5 + 0.45 * (best_hits / max(total_hits, 1))), 3)
    return {
        "language": best_lang,
        "name": names[best_lang],
        "confidence": confidence,
        "method": "heuristic:stopword_overlap",
    }

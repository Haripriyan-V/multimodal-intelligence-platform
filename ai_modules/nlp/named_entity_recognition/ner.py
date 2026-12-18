"""Named Entity Recognition (NER) using spaCy en_core_web_sm with regex fallback."""

from __future__ import annotations

from collections import Counter
import re
from typing import Any, Dict, List

from ai_modules.nlp.preprocessing.text_cleaner import get_spacy_nlp

_ORG_HINTS = {
    "corporation", "corp", "inc", "ltd", "llc", "bank", "group", "university",
    "technologies", "systems", "solutions", "institute", "foundation",
}
_MONEY_RE = re.compile(
    r"(?:\$|USD\s?|EUR\s?|GBP\s?)\d+(?:,\d{3})*(?:\.\d+)?(?:\s?(?:million|billion|thousand|M|B|K))?",
    re.IGNORECASE,
)
_PERCENT_RE = re.compile(r"\b\d+(?:\.\d+)?%")
_DATE_RE = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|October|November|December)\s+\d{1,2}(?:,\s*\d{4})?\b"
    r"|\b\d{4}-\d{2}-\d{2}\b|\bQ[1-4]\s+\d{4}\b",
    re.IGNORECASE,
)
_PROPER_PHRASE_RE = re.compile(r"\b(?:[A-Z][a-zA-Z&.-]+(?:\s+[A-Z][a-zA-Z&.-]+)+)\b")


def _regex_extract_entities(text: str) -> List[Dict[str, Any]]:
    entities: List[Dict[str, Any]] = []
    seen_spans: set[tuple[int, int]] = set()

    def _add(match: re.Match[str], label: str) -> None:
        span = (match.start(), match.end())
        if any(not (span[1] <= s[0] or span[0] >= s[1]) for s in seen_spans):
            return
        seen_spans.add(span)
        entities.append(
            {
                "text": match.group(0),
                "label": label,
                "start_char": int(span[0]),
                "end_char": int(span[1]),
            }
        )

    for m in _MONEY_RE.finditer(text):
        _add(m, "MONEY")
    for m in _PERCENT_RE.finditer(text):
        _add(m, "PERCENT")
    for m in _DATE_RE.finditer(text):
        _add(m, "DATE")
    for m in _PROPER_PHRASE_RE.finditer(text):
        phrase_words = {w.lower().strip(".") for w in m.group(0).split()}
        label = "ORG" if (phrase_words & _ORG_HINTS) else "ENTITY"
        _add(m, label)

    entities.sort(key=lambda item: item["start_char"])
    return entities


def extract_named_entities(text: str) -> Dict[str, Any]:
    """Identify named entities (PERSON, ORG, GPE/LOC, DATE, MONEY, etc.) with spaCy or regex fallback."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input text must be a non-empty string.")

    nlp = get_spacy_nlp()
    if nlp is None:
        entities = _regex_extract_entities(text.strip())
        counts = Counter(ent["label"] for ent in entities)
        return {
            "model": "fallback:regex_ner",
            "fallback_reason": (
                "spaCy model 'en_core_web_sm' is unavailable; used deterministic regex/proper-noun NER fallback."
            ),
            "total_entities": len(entities),
            "entity_counts": dict(counts),
            "entities": entities,
        }

    doc = nlp(text.strip())
    entities = []
    counts = Counter()

    for ent in doc.ents:
        counts[ent.label_] += 1
        entities.append(
            {
                "text": ent.text,
                "label": ent.label_,
                "start_char": int(ent.start_char),
                "end_char": int(ent.end_char),
            }
        )

    return {
        "model": "spacy:en_core_web_sm",
        "fallback_reason": None,
        "total_entities": len(entities),
        "entity_counts": dict(counts),
        "entities": entities,
    }

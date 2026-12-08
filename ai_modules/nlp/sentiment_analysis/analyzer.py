"""Baseline lexicon sentiment analysis and transformer integration boundary."""

from __future__ import annotations

from typing import Any, Dict, List

from ai_modules.nlp.preprocessing.text_cleaner import tokenize_text

POSITIVE_WORDS = {
    "accurate", "awesome", "balanced", "clear", "effective", "efficient", "excellent",
    "fast", "favorable", "good", "great", "helpful", "improved", "improvement",
    "intuitive", "positive", "reliable", "robust", "satisfied", "smooth", "strong",
    "success", "successful", "valuable", "wonderful",
}

NEGATIVE_WORDS = {
    "bad", "broken", "bug", "confusing", "crash", "delay", "delayed", "difficult",
    "error", "fail", "failed", "failure", "frustrating", "inaccurate", "incomplete",
    "issue", "negative", "poor", "problem", "risk", "slow", "terrible", "unable",
    "unclear", "unstable", "weak", "worse", "worst", "wrong",
}

NEGATORS = {"not", "no", "never", "hardly", "neither", "nor", "without"}


def analyze_sentiment_lexicon(text: str) -> Dict[str, Any]:
    """Compute baseline lexicon-based sentiment with simple negation handling."""
    tokens = tokenize_text(text, remove_stopwords=False)
    if not tokens:
        raise ValueError("Text contains no analyzable tokens.")

    pos_matches: List[str] = []
    neg_matches: List[str] = []
    score_sum = 0.0

    for idx, tok in enumerate(tokens):
        negated = idx > 0 and tokens[idx - 1] in NEGATORS
        if tok in POSITIVE_WORDS:
            if negated:
                score_sum -= 1.0
                neg_matches.append(f"not {tok}")
            else:
                score_sum += 1.0
                pos_matches.append(tok)
        elif tok in NEGATIVE_WORDS:
            if negated:
                score_sum += 0.5
                pos_matches.append(f"not {tok}")
            else:
                score_sum -= 1.0
                neg_matches.append(tok)

    matched_total = len(pos_matches) + len(neg_matches)
    polarity = round(score_sum / max(matched_total, 1), 4) if matched_total > 0 else 0.0

    if polarity >= 0.2:
        label = "positive"
    elif polarity <= -0.2:
        label = "negative"
    else:
        label = "neutral"

    return {
        "method": "lexicon_baseline",
        "label": label,
        "polarity_score": polarity,
        "positive_matches": pos_matches,
        "negative_matches": neg_matches,
        "limitations": [
            "Lexicon baseline cannot reliably detect sarcasm, domain-specific jargon, or complex context.",
            "Transformer-based sentiment, NER, and summarization require pretrained Hugging Face models or HUGGINGFACE_API_TOKEN.",
        ],
    }

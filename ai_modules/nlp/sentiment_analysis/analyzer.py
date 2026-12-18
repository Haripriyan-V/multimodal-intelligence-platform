"""Transformer and lexicon sentiment analysis with sentence-level distribution."""

from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List

from ai_modules.nlp.preprocessing.text_cleaner import split_sentences, tokenize_text

POSITIVE_WORDS = {
    "accurate", "awesome", "balanced", "clear", "effective", "efficient", "excellent",
    "fast", "favorable", "gain", "good", "great", "growth", "helpful", "improved",
    "improvement", "intuitive", "positive", "profit", "reliable", "robust", "satisfied",
    "smooth", "strong", "success", "successful", "surge", "valuable", "wonderful",
}

NEGATIVE_WORDS = {
    "bad", "broken", "bug", "confusing", "crash", "decline", "delay", "delayed",
    "difficult", "drop", "error", "fail", "failed", "failure", "frustrating",
    "inaccurate", "incomplete", "issue", "loss", "negative", "poor", "problem",
    "risk", "slow", "terrible", "unable", "unclear", "unstable", "weak", "worse",
    "worst", "wrong",
}

NEGATORS = {"not", "no", "never", "hardly", "neither", "nor", "without"}


@lru_cache(maxsize=2)
def _get_transformer_sentiment_pipeline(allow_download: bool = False):
    import os

    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    from transformers import pipeline

    return pipeline(
        "sentiment-analysis",
        model="distilbert-base-uncased-finetuned-sst-2-english",
        device=-1,
        model_kwargs={"local_files_only": not allow_download},
    )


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

    confidence = round(min(0.95, 0.5 + abs(polarity) * 0.4), 4) if matched_total > 0 else 0.5
    return {
        "method": "lexicon_baseline",
        "label": label,
        "confidence": confidence,
        "polarity_score": polarity,
        "positive_matches": pos_matches,
        "negative_matches": neg_matches,
        "limitations": [
            "Lexicon baseline cannot reliably detect sarcasm or nuanced context.",
        ],
    }


def analyze_sentiment(
    text: str,
    use_transformer: bool = True,
    allow_model_download: bool = False,
) -> Dict[str, Any]:
    """Run transformer sentiment analysis (if cached/available) with sentence distribution and fallback."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Input text must be a non-empty string.")

    sentences = split_sentences(text)[:25] or [text.strip()]
    method = "lexicon_baseline"
    fallback_reason: str | None = None
    overall_label = "neutral"
    overall_confidence = 0.5
    sentence_breakdown: List[Dict[str, Any]] = []
    counts = {"positive": 0, "neutral": 0, "negative": 0}

    if use_transformer:
        try:
            clf = _get_transformer_sentiment_pipeline(allow_download=allow_model_download)
            doc_res = clf(text[:1500], truncation=True)[0]
            raw_lbl = str(doc_res["label"]).lower()
            score = round(float(doc_res["score"]), 4)
            overall_label = "neutral" if score < 0.62 else ("positive" if "pos" in raw_lbl else "negative")
            overall_confidence = score
            method = "transformer:distilbert-base-uncased-finetuned-sst-2-english"

            sent_preds = clf([s[:512] for s in sentences], truncation=True)
            for sent_text, pred in zip(sentences, sent_preds):
                s_score = round(float(pred["score"]), 4)
                s_raw = str(pred["label"]).lower()
                s_lbl = "neutral" if s_score < 0.62 else ("positive" if "pos" in s_raw else "negative")
                counts[s_lbl] += 1
                sentence_breakdown.append(
                    {"sentence": sent_text[:180], "label": s_lbl, "confidence": s_score}
                )
        except Exception as exc:
            fallback_reason = f"Transformer pipeline unavailable ({exc}); used lexicon baseline."

    if method == "lexicon_baseline":
        lex = analyze_sentiment_lexicon(text)
        overall_label = lex["label"]
        overall_confidence = lex["confidence"]
        for sent_text in sentences:
            try:
                s_lex = analyze_sentiment_lexicon(sent_text)
            except Exception:
                s_lex = {"label": "neutral", "confidence": 0.5}
            counts[s_lex["label"]] += 1
            sentence_breakdown.append(
                {
                    "sentence": sent_text[:180],
                    "label": s_lex["label"],
                    "confidence": s_lex["confidence"],
                }
            )

    total_sents = max(len(sentence_breakdown), 1)
    distribution = {
        k: {"count": v, "percentage": round((v / total_sents) * 100.0, 1)}
        for k, v in counts.items()
    }

    lex_diag = analyze_sentiment_lexicon(text)
    return {
        "method": method,
        "label": overall_label,
        "confidence": overall_confidence,
        "polarity_score": lex_diag["polarity_score"],
        "positive_matches": lex_diag["positive_matches"],
        "negative_matches": lex_diag["negative_matches"],
        "distribution": distribution,
        "sentence_breakdown": sentence_breakdown,
        "fallback_reason": fallback_reason,
        "limitations": [
            "Automated sentiment reflects statistical language patterns and may misread domain jargon or irony.",
        ],
    }

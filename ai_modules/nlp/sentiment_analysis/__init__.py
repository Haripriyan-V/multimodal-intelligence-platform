"""NLP sentiment analysis submodule."""

from ai_modules.nlp.sentiment_analysis.analyzer import (
    analyze_sentiment,
    analyze_sentiment_lexicon,
)

__all__ = ["analyze_sentiment_lexicon", "analyze_sentiment"]

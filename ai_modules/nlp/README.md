# Natural Language Processing (`ai_modules/nlp/`)

## Responsibility

The `nlp/` module processes and extracts structured meaning from unstructured textual data, including documents, user queries, reviews, and reports.

## Directory Layout

- `preprocessing/` — Tokenization, normalization, stopword removal, lemmatization, and text cleaning pipelines.
- `text_classification/` — Topic categorization and multi-label document classification models.
- `sentiment_analysis/` — Polarity, emotion, and aspect-based sentiment scoring.
- `named_entity_recognition/` — Extraction of entities (people, organizations, locations, dates, domain terms).
- `text_summarization/` — Extractive and abstractive summarization pipelines for long-form text.
- `language_detection/` — Automated identification of input text language prior to downstream processing.

## Intended Future Implementation

- Combine lightweight linguistic pipelines (NLTK, spaCy) with transformer-based models (Hugging Face) for high-accuracy text understanding.
- Provide unified JSON schemas for extracted entities, sentiment scores, and summaries so they can feed both the UI and `decision_support/`.

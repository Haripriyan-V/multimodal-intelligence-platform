"""Tests for Phase 7 AI module foundations: NLP, Computer Vision, and Generative AI."""

import io
from PIL import Image
import pytest

from ai_modules.computer_vision import classify_image_extensible, preprocess_image
from ai_modules.generative_ai import (
    ProviderConfigurationError,
    get_llm_provider,
    list_prompt_templates,
    render_prompt,
)
from ai_modules.nlp import (
    analyze_sentiment_lexicon,
    normalize_text,
    preprocess_text_pipeline,
    tokenize_text,
)


def _sample_png_bytes() -> bytes:
    img = Image.new("RGB", (64, 48), color=(40, 120, 200))
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def test_nlp_preprocessing_and_lexicon_sentiment():
    raw = "Visit https://example.com! The system is fast and reliable, not broken."
    normalized = normalize_text(raw, remove_punctuation=True)
    assert "https" not in normalized

    tokens = tokenize_text(raw, remove_stopwords=True)
    assert "fast" in tokens
    assert "the" not in tokens

    summary = preprocess_text_pipeline(raw)
    assert summary["token_count"] > 0
    assert len(summary["top_keywords"]) > 0

    sentiment = analyze_sentiment_lexicon(raw)
    assert sentiment["method"] == "lexicon_baseline"
    assert sentiment["label"] in {"positive", "neutral", "negative"}
    assert len(sentiment["limitations"]) >= 1


def test_computer_vision_preprocessing_and_honest_classification(tmp_path):
    png_bytes = _sample_png_bytes()
    tensor, meta = preprocess_image(png_bytes, target_size=(128, 128), normalize=True)
    assert tensor.shape == (128, 128, 3)
    assert meta["original_width"] == 64
    assert meta["original_height"] == 48
    assert 0.0 <= meta["mean_brightness"] <= 1.0

    cls_res = classify_image_extensible(png_bytes, pretrained_weights_dir=tmp_path)
    assert cls_res["status"] == "pretrained_model_required"
    assert cls_res["predictions"] == []
    assert len(cls_res["requirements"]) >= 1


def test_generative_ai_templates_and_unconfigured_provider():
    templates = list_prompt_templates()
    assert len(templates) == 3

    rendered = render_prompt(
        "dataset_insight_summary",
        dataset_name="sample.csv",
        goal="Inspect missingness",
        eda_context="10 rows, 3 cols",
    )
    assert "sample.csv" in rendered["user_prompt"]

    provider = get_llm_provider("openai", api_key="your-openai-api-key")
    assert provider.is_configured() is False
    with pytest.raises(ProviderConfigurationError):
        provider.generate("Summarize this dataset")

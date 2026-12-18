"""Tests for Phase 3 NLP module: preprocessing, NER, sentiment, summarization, classification, QA."""

import io
from docx import Document
import pytest

from ai_modules.nlp import (
    analyze_sentiment,
    answer_question_from_text,
    classify_text,
    extract_named_entities,
    extract_text_from_upload,
    lemmatize_text,
    preprocess_text_pipeline,
    stem_tokens,
    summarize_text,
)


SAMPLE_DOC = (
    "Acme Corporation reported a 18% revenue surge to $4.5 million in New York on January 15, 2025. "
    "CEO Jane Doe highlighted strong cloud adoption and reliable customer retention across enterprise accounts. "
    "However, supply chain delays in Chicago increased quarterly logistics expenses by 7%. "
    "Analysts remain optimistic about long-term profitability if delivery bottlenecks are resolved quickly."
)


def test_nlp_preprocessing_stemming_lemmatization_and_keywords():
    prep = preprocess_text_pipeline(SAMPLE_DOC, top_k_keywords=6)
    assert prep["sentence_count"] == 4
    assert prep["token_count"] > 20
    assert len(prep["stemmed_sample"]) > 0
    assert len(prep["lemmatized_sample"]) > 0
    assert len(prep["top_keywords"]) > 0

    stems = stem_tokens(["running", "reported", "optimistically"])
    assert "run" in stems

    lemmas = lemmatize_text("Companies were reporting stronger profits.")
    assert "company" in lemmas or "profit" in lemmas


def test_nlp_ner_spacy():
    ner = extract_named_entities(SAMPLE_DOC)
    assert ner["model"] == "spacy:en_core_web_sm"
    assert ner["total_entities"] >= 3
    labels = {e["label"] for e in ner["entities"]}
    assert "ORG" in labels or "GPE" in labels or "DATE" in labels


def test_nlp_sentiment_distribution_and_fallback():
    res = analyze_sentiment(SAMPLE_DOC, use_transformer=False)
    assert res["method"] == "lexicon_baseline"
    assert res["label"] in {"positive", "neutral", "negative"}
    assert set(res["distribution"].keys()) == {"positive", "neutral", "negative"}
    assert len(res["sentence_breakdown"]) == 4


def test_nlp_summarization_classification_and_qa():
    summary = summarize_text(SAMPLE_DOC, max_sentences=2, mode="extractive")
    assert summary["method"] == "extractive:tfidf"
    assert len(summary["selected_sentences"]) == 2

    cls = classify_text(
        SAMPLE_DOC,
        categories=["Finance & Markets", "Healthcare & Science", "Sports"],
        mode="semantic",
    )
    assert cls["predicted_category"] == "Finance & Markets"
    assert 0.0 <= cls["confidence"] <= 1.0

    qa = answer_question_from_text(
        context=SAMPLE_DOC,
        question="Where did supply chain delays happen?",
        use_transformer=False,
    )
    assert "Chicago" in qa["answer"]
    assert len(qa["supporting_passages"]) >= 1


def test_nlp_document_upload_extraction():
    txt, ext = extract_text_from_upload("notes.txt", b"Quarterly profit rose 12%.")
    assert ext == ".txt"
    assert "Quarterly profit" in txt

    doc = Document()
    doc.add_paragraph("First paragraph from Word document.")
    buf = io.BytesIO()
    doc.save(buf)
    docx_txt, docx_ext = extract_text_from_upload("report.docx", buf.getvalue())
    assert docx_ext == ".docx"
    assert "First paragraph" in docx_txt

    with pytest.raises(ValueError, match="Unsupported text file extension"):
        extract_text_from_upload("image.png", b"123")


def test_decimal_aware_sentence_splitting_and_spacy_fallbacks(monkeypatch):
    from ai_modules.nlp import detect_language, split_sentences

    decimal_text = (
        "Acme Corporation reported an 18% revenue surge to $4.5 million in New York on January 15, 2025. "
        "Dr. Jane Doe saw 3.25x growth! Is that sustainable?"
    )

    # Active spaCy path
    spacy_sents = split_sentences(decimal_text)
    assert len(spacy_sents) == 3
    assert any("$4.5 million" in s for s in spacy_sents)

    # Regex fallback path (spaCy unavailable)
    monkeypatch.setattr("ai_modules.nlp.preprocessing.text_cleaner.get_spacy_nlp", lambda: None)
    monkeypatch.setattr("ai_modules.nlp.named_entity_recognition.ner.get_spacy_nlp", lambda: None)

    fallback_sents = split_sentences(decimal_text)
    assert len(fallback_sents) == 3
    assert any("$4.5 million" in s for s in fallback_sents)
    assert any("3.25x" in s for s in fallback_sents)

    ner_fallback = extract_named_entities(decimal_text)
    assert ner_fallback["model"] == "fallback:regex_ner"
    assert ner_fallback["fallback_reason"] is not None
    assert ner_fallback["total_entities"] >= 3
    labels = {e["label"] for e in ner_fallback["entities"]}
    assert "MONEY" in labels
    assert "PERCENT" in labels

    lang = detect_language(decimal_text)
    assert lang["language"] == "en"

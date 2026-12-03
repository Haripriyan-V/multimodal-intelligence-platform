# Generative AI (`ai_modules/generative_ai/`)

## Responsibility

The `generative_ai/` module powers natural-language reasoning, contextual question answering, Retrieval-Augmented Generation (RAG), and interactive AI assistance across analytical outputs from all other modalities.

## Directory Layout

- `llm/` — Model client wrappers, provider abstractions, and response-streaming interfaces.
- `prompt_engineering/` — Versioned prompt templates, system instructions, and structured-output schemas.
- `rag/` — Document chunking, retrieval pipelines, and context grounding workflows.
- `embeddings/` — Vector embedding generation and vector store indexing/query helpers.
- `chatbots/` — Conversational state management and multimodal assistant orchestration.

## Intended Future Implementation

- Build provider-agnostic LLM and LangChain workflows grounded in uploaded datasets, NLP extractions, and CV findings.
- Support explainable natural-language summaries and interactive Q&A inside the platform assistant.

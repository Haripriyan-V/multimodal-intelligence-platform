"""Generative AI module: provider abstraction, prompt engineering, and grounded assistant."""

from ai_modules.generative_ai.chatbots.assistant import (
    ConversationMemoryStore,
    build_dataset_query_context,
    get_conversation_store,
    render_analytical_report_prompt,
    run_grounded_assistant,
)
from ai_modules.generative_ai.embeddings.embedder import TextEmbedder
from ai_modules.generative_ai.llm.provider import (
    BaseLLMProvider,
    GeminiProvider,
    GroqProvider,
    HuggingFaceProvider,
    OllamaProvider,
    OpenAIProvider,
    OpenRouterProvider,
    ProviderConfigurationError,
    get_llm_provider,
)
from ai_modules.generative_ai.prompt_engineering.templates import (
    list_prompt_templates,
    render_prompt,
)
from ai_modules.generative_ai.rag.pipeline import DocumentChunk, RagDocumentIndex, chunk_text

__all__ = [
    "BaseLLMProvider",
    "OpenAIProvider",
    "HuggingFaceProvider",
    "GeminiProvider",
    "GroqProvider",
    "OpenRouterProvider",
    "OllamaProvider",
    "ProviderConfigurationError",
    "get_llm_provider",
    "list_prompt_templates",
    "render_prompt",
    "ConversationMemoryStore",
    "get_conversation_store",
    "build_dataset_query_context",
    "run_grounded_assistant",
    "render_analytical_report_prompt",
    "TextEmbedder",
    "DocumentChunk",
    "RagDocumentIndex",
    "chunk_text",
]

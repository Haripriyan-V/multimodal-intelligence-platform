"""Generative AI module: provider abstraction, intent routing, RAG, and unified assistant."""

from ai_modules.generative_ai.chatbots.assistant import (
    ConversationMemoryStore,
    build_dataset_query_context,
    get_conversation_store,
    invoke_llm_with_fallback,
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
from ai_modules.generative_ai.routing import (
    ASSISTANT_MODES,
    INTENT_CATEGORIES,
    RoutingDecision,
    classify_query_intent,
    extract_inline_text_payload,
)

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
    "invoke_llm_with_fallback",
    "run_grounded_assistant",
    "render_analytical_report_prompt",
    "TextEmbedder",
    "DocumentChunk",
    "RagDocumentIndex",
    "chunk_text",
    "ASSISTANT_MODES",
    "INTENT_CATEGORIES",
    "RoutingDecision",
    "classify_query_intent",
    "extract_inline_text_payload",
]

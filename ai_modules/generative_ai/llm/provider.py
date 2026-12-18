"""Provider-agnostic LLM abstraction without fabricated completions."""

from __future__ import annotations

from abc import ABC, abstractmethod
import os
from typing import Any, Dict, Optional

import httpx

PLACEHOLDER_KEYS = {
    "",
    "your-openai-api-key",
    "your-huggingface-token",
    "your-gemini-api-key",
    "your-groq-api-key",
    "your-openrouter-api-key",
    "changeme",
    "change-me",
}


class ProviderConfigurationError(RuntimeError):
    """Raised when an external LLM API call is attempted without valid credentials."""


class BaseLLMProvider(ABC):
    """Abstract base class for Generative AI model providers."""

    provider_name: str

    @abstractmethod
    def is_configured(self) -> bool:
        """Return True if the provider has non-placeholder credentials configured."""

    @abstractmethod
    def status(self) -> Dict[str, Any]:
        """Return diagnostic provider readiness metadata without exposing secrets."""

    @abstractmethod
    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 400,
    ) -> Dict[str, Any]:
        """Invoke the LLM provider and return structured text response."""


class _OpenAICompatibleProvider(BaseLLMProvider):
    """Shared REST client for OpenAI-compatible Chat Completions providers."""

    endpoint_url: str
    required_env_var: str
    default_model_name: str
    extra_headers: Dict[str, str] = {}

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        raw_key = api_key if api_key is not None else os.getenv(self.required_env_var, "")
        self.api_key = raw_key.strip()
        self.model_name = model_name or self.default_model_name

    def is_configured(self) -> bool:
        return self.api_key not in PLACEHOLDER_KEYS and len(self.api_key) > 10

    def status(self) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "configured": self.is_configured(),
            "required_env_var": self.required_env_var,
        }

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 400,
    ) -> Dict[str, Any]:
        if not self.is_configured():
            raise ProviderConfigurationError(
                f"{self.required_env_var} is not configured. Add a valid key in .env to enable live LLM generation."
            )

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            **self.extra_headers,
        }
        response = httpx.post(
            self.endpoint_url,
            headers=headers,
            json={
                "model": self.model_name,
                "messages": messages,
                "temperature": temperature,
                "max_tokens": max_tokens,
            },
            timeout=30.0,
        )
        response.raise_for_status()
        payload = response.json()
        choices = payload.get("choices") or []
        content = (
            choices[0]["message"]["content"]
            if choices and isinstance(choices[0], dict) and "message" in choices[0]
            else str(payload)
        )
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "content": content,
            "usage": payload.get("usage", {}),
        }


class OpenAIProvider(_OpenAICompatibleProvider):
    """OpenAI Chat Completions REST provider."""

    provider_name = "openai"
    endpoint_url = "https://api.openai.com/v1/chat/completions"
    required_env_var = "OPENAI_API_KEY"
    default_model_name = "gpt-4o-mini"

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        super().__init__(
            api_key=api_key,
            model_name=model_name or os.getenv("LLM_MODEL_NAME", self.default_model_name),
        )


class HuggingFaceProvider(_OpenAICompatibleProvider):
    """Hugging Face Inference Router Chat Completions provider."""

    provider_name = "huggingface"
    endpoint_url = "https://router.huggingface.co/v1/chat/completions"
    required_env_var = "HUGGINGFACE_API_TOKEN"
    default_model_name = "meta-llama/Llama-3.1-8B-Instruct"


class GroqProvider(_OpenAICompatibleProvider):
    """Groq Cloud REST provider (fast inference with free API tier)."""

    provider_name = "groq"
    endpoint_url = "https://api.groq.com/openai/v1/chat/completions"
    required_env_var = "GROQ_API_KEY"
    default_model_name = "llama-3.3-70b-versatile"


class OpenRouterProvider(_OpenAICompatibleProvider):
    """OpenRouter REST provider (supports free-tier community models)."""

    provider_name = "openrouter"
    endpoint_url = "https://openrouter.ai/api/v1/chat/completions"
    required_env_var = "OPENROUTER_API_KEY"
    default_model_name = "meta-llama/llama-3.3-70b-instruct:free"


class GeminiProvider(BaseLLMProvider):
    """Google Gemini Generative Language REST provider (free tier via AI Studio)."""

    provider_name = "gemini"

    def __init__(
        self,
        api_key: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        self.api_key = (
            api_key if api_key is not None else os.getenv("GEMINI_API_KEY", "")
        ).strip()
        self.model_name = model_name or os.getenv("GEMINI_MODEL_NAME", "gemini-3.5-flash-lite")

    def is_configured(self) -> bool:
        return self.api_key not in PLACEHOLDER_KEYS and len(self.api_key) > 10

    def status(self) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "configured": self.is_configured(),
            "required_env_var": "GEMINI_API_KEY",
        }

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 400,
    ) -> Dict[str, Any]:
        if not self.is_configured():
            raise ProviderConfigurationError(
                "GEMINI_API_KEY is not configured. Create a free key in Google AI Studio and add it to .env."
            )

        body: Dict[str, Any] = {
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": temperature,
                "maxOutputTokens": max(int(max_tokens), 1024),
            },
        }
        if system_prompt:
            body["systemInstruction"] = {"parts": [{"text": system_prompt}]}

        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.model_name}:generateContent"
        response = httpx.post(
            url,
            headers={"x-goog-api-key": self.api_key, "Content-Type": "application/json"},
            json=body,
            timeout=30.0,
        )
        response.raise_for_status()
        payload = response.json()
        candidates = payload.get("candidates") or []
        parts = (
            candidates[0].get("content", {}).get("parts", [])
            if candidates and isinstance(candidates[0], dict)
            else []
        )
        visible_parts = [
            p.get("text", "")
            for p in parts
            if isinstance(p, dict) and not p.get("thought")
        ]
        text = "".join(visible_parts) or "".join(
            p.get("text", "") for p in parts if isinstance(p, dict)
        )
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "content": text or str(payload),
            "usage": payload.get("usageMetadata", {}),
        }


class OllamaProvider(BaseLLMProvider):
    """Local Ollama REST provider (no API key or cloud billing required)."""

    provider_name = "ollama"

    def __init__(
        self,
        base_url: Optional[str] = None,
        model_name: Optional[str] = None,
    ):
        self.base_url = (
            base_url if base_url is not None else os.getenv("OLLAMA_BASE_URL", "")
        ).strip().rstrip("/")
        self.model_name = model_name or os.getenv("OLLAMA_MODEL_NAME", "llama3.2")

    def is_configured(self) -> bool:
        return bool(self.base_url)

    def status(self) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "configured": self.is_configured(),
            "required_env_var": "OLLAMA_BASE_URL",
        }

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        temperature: float = 0.2,
        max_tokens: int = 400,
    ) -> Dict[str, Any]:
        if not self.is_configured():
            raise ProviderConfigurationError(
                "OLLAMA_BASE_URL is not configured (e.g., http://localhost:11434 in .env)."
            )

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = httpx.post(
            f"{self.base_url}/api/chat",
            json={
                "model": self.model_name,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature, "num_predict": max_tokens},
            },
            timeout=60.0,
        )
        response.raise_for_status()
        payload = response.json()
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "content": payload.get("message", {}).get("content", ""),
        }


PROVIDER_CLASSES = {
    "openai": OpenAIProvider,
    "huggingface": HuggingFaceProvider,
    "gemini": GeminiProvider,
    "groq": GroqProvider,
    "openrouter": OpenRouterProvider,
    "ollama": OllamaProvider,
}


def get_llm_provider(
    provider: str = "openai",
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
) -> BaseLLMProvider:
    """Instantiate a configured or inspectable LLM provider."""
    normalized = provider.strip().lower()
    if normalized == "ollama":
        return OllamaProvider(base_url=api_key, model_name=model_name)
    cls = PROVIDER_CLASSES.get(normalized)
    if cls is None:
        raise ValueError(
            f"Unsupported LLM provider '{provider}'. Supported: {sorted(PROVIDER_CLASSES.keys())}"
        )
    return cls(api_key=api_key, model_name=model_name)

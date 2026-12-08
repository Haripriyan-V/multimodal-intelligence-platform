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


class OpenAIProvider(BaseLLMProvider):
    """OpenAI Chat Completions REST provider."""

    provider_name = "openai"

    def __init__(self, api_key: Optional[str] = None, model_name: Optional[str] = None):
        self.api_key = (api_key if api_key is not None else os.getenv("OPENAI_API_KEY", "")).strip()
        self.model_name = model_name or os.getenv("LLM_MODEL_NAME", "gpt-4o-mini")

    def is_configured(self) -> bool:
        return self.api_key not in PLACEHOLDER_KEYS and len(self.api_key) > 10

    def status(self) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "configured": self.is_configured(),
            "required_env_var": "OPENAI_API_KEY",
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
                "OPENAI_API_KEY is not configured. Add a valid key in .env to enable live LLM generation."
            )

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = httpx.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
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
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "content": payload["choices"][0]["message"]["content"],
            "usage": payload.get("usage", {}),
        }


class HuggingFaceProvider(BaseLLMProvider):
    """Hugging Face Inference API provider."""

    provider_name = "huggingface"

    def __init__(
        self,
        api_token: Optional[str] = None,
        model_name: str = "mistralai/Mistral-7B-Instruct-v0.2",
    ):
        self.api_token = (
            api_token if api_token is not None else os.getenv("HUGGINGFACE_API_TOKEN", "")
        ).strip()
        self.model_name = model_name

    def is_configured(self) -> bool:
        return self.api_token not in PLACEHOLDER_KEYS and len(self.api_token) > 10

    def status(self) -> Dict[str, Any]:
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "configured": self.is_configured(),
            "required_env_var": "HUGGINGFACE_API_TOKEN",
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
                "HUGGINGFACE_API_TOKEN is not configured. Add a valid token in .env to enable Hugging Face inference."
            )

        full_prompt = f"{system_prompt}\n\n{prompt}" if system_prompt else prompt
        response = httpx.post(
            f"https://api-inference.huggingface.co/models/{self.model_name}",
            headers={"Authorization": f"Bearer {self.api_token}"},
            json={
                "inputs": full_prompt,
                "parameters": {"temperature": temperature, "max_new_tokens": max_tokens},
            },
            timeout=30.0,
        )
        response.raise_for_status()
        payload = response.json()
        text = payload[0].get("generated_text", "") if isinstance(payload, list) and payload else str(payload)
        return {
            "provider": self.provider_name,
            "model_name": self.model_name,
            "content": text,
        }


def get_llm_provider(
    provider: str = "openai",
    api_key: Optional[str] = None,
    model_name: Optional[str] = None,
) -> BaseLLMProvider:
    """Instantiate a configured or inspectable LLM provider."""
    normalized = provider.strip().lower()
    if normalized == "openai":
        return OpenAIProvider(api_key=api_key, model_name=model_name)
    if normalized == "huggingface":
        return HuggingFaceProvider(
            api_token=api_key,
            model_name=model_name or "mistralai/Mistral-7B-Instruct-v0.2",
        )
    raise ValueError(f"Unsupported LLM provider '{provider}'. Supported: ['openai', 'huggingface']")

"""Service layer for NLP, Computer Vision, and Generative AI foundations."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import UploadFile

from ai_modules.computer_vision import classify_image_extensible
from ai_modules.generative_ai import (
    get_llm_provider,
    list_prompt_templates,
    render_prompt,
)
from ai_modules.nlp import analyze_sentiment_lexicon, preprocess_text_pipeline
from backend.config.settings import Settings


class AIModulesService:
    """Coordinate NLP, Computer Vision, and Generative AI foundation capabilities."""

    def __init__(self, settings: Settings):
        self.settings = settings

    @staticmethod
    def analyze_text(text: str, top_k_keywords: int = 8) -> Dict[str, Any]:
        preprocessing = preprocess_text_pipeline(text=text, top_k_keywords=top_k_keywords)
        sentiment = analyze_sentiment_lexicon(text=text)
        return {"preprocessing": preprocessing, "sentiment": sentiment}

    async def inspect_and_classify_image(self, file: UploadFile) -> Dict[str, Any]:
        content = await file.read()
        return classify_image_extensible(
            source=content,
            pretrained_weights_dir=self.settings.models_dir / "pretrained",
        )

    def get_capabilities(self) -> Dict[str, Any]:
        openai_status = get_llm_provider(
            "openai",
            api_key=self.settings.openai_api_key,
            model_name=self.settings.llm_model_name,
        ).status()
        hf_status = get_llm_provider(
            "huggingface",
            api_key=self.settings.huggingface_api_token,
        ).status()
        return {
            "nlp": {
                "local_features": ["text_normalization", "tokenization", "keyword_extraction", "lexicon_sentiment"],
                "external_requirements": ["Hugging Face token or local transformer weights for NER/summarization"],
            },
            "computer_vision": {
                "local_features": ["rgb_resizing", "tensor_normalization", "channel_statistics", "edge_activity_score"],
                "external_requirements": ["Pretrained PyTorch/TensorFlow/YOLO weights in models/pretrained/"],
            },
            "generative_ai": {
                "prompt_templates": list_prompt_templates(),
                "providers": [openai_status, hf_status],
            },
        }

    def preview_prompt(
        self,
        template_name: str,
        variables: Dict[str, Any],
        provider: str = "openai",
    ) -> Dict[str, Any]:
        rendered = render_prompt(template_name=template_name, **variables)
        api_key = (
            self.settings.openai_api_key
            if provider == "openai"
            else self.settings.huggingface_api_token
        )
        llm_provider = get_llm_provider(
            provider=provider,
            api_key=api_key,
            model_name=self.settings.llm_model_name if provider == "openai" else None,
        )
        return {
            "rendered_prompt": rendered,
            "provider_status": llm_provider.status(),
        }

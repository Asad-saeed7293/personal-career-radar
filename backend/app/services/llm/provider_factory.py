from __future__ import annotations

from typing import Any

from app.config import Settings
from app.services.llm.base import LLMProvider, LLMProviderError
from app.services.llm.null_provider import NullProvider
from app.services.llm.openai_provider import OpenAIProvider


def get_llm_provider(settings: Settings) -> LLMProvider:
    if settings.openai_api_key:
        return OpenAIProvider(
            api_key=settings.openai_api_key,
            base_url=settings.openai_base_url,
            model=settings.openai_model,
        )
    return NullProvider()


async def generate_with_fallback(provider: LLMProvider, fn_name: str, *args: Any) -> Any:
    try:
        method = getattr(provider, fn_name)
        return await method(*args)
    except LLMProviderError:
        fallback = NullProvider()
        method = getattr(fallback, fn_name)
        return await method(*args)

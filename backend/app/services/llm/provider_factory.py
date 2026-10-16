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


async def generate_with_fallback_tracked(provider: LLMProvider, fn_name: str, *args: Any) -> tuple[Any, bool]:
    """Like generate_with_fallback, but also reports whether the primary provider succeeded."""
    try:
        method = getattr(provider, fn_name)
        return await method(*args), True
    except LLMProviderError:
        fallback = NullProvider()
        method = getattr(fallback, fn_name)
        return await method(*args), False


async def generate_with_fallback(provider: LLMProvider, fn_name: str, *args: Any) -> Any:
    result, _used_primary = await generate_with_fallback_tracked(provider, fn_name, *args)
    return result

from __future__ import annotations

import logging
from typing import Any

from app.config import Settings
from app.services.llm.base import LLMProvider, LLMProviderError
from app.services.llm.gemini_provider import GeminiProvider
from app.services.llm.anthropic_provider import AnthropicProvider
from app.services.llm.null_provider import NullProvider
from app.services.llm.ollama_provider import OllamaProvider
from app.services.llm.openai_provider import OpenAIProvider

logger = logging.getLogger(__name__)


def get_llm_provider(settings: Settings, preferences: dict | None = None) -> LLMProvider:
    preferences = preferences or {}
    provider_name = preferences.get("provider", settings.llm_provider).lower()

    if provider_name == "template":
        return NullProvider()
    api_key = preferences.get("api_key")
    if provider_name == "openai" and (api_key or settings.openai_api_key):
        return OpenAIProvider(
            api_key=api_key or settings.openai_api_key,
            base_url=preferences.get("endpoint") or settings.openai_base_url,
            model=preferences.get("model") or settings.openai_model,
        )
    if provider_name == "anthropic" and api_key:
        return AnthropicProvider(
            api_key=api_key,
            base_url=preferences.get("endpoint") or "https://api.anthropic.com/v1",
            model=preferences.get("model") or "claude-sonnet-4-6",
        )
    if provider_name == "openai_compatible" and api_key:
        return OpenAIProvider(
            api_key=api_key,
            base_url=preferences.get("endpoint", ""),
            model=preferences.get("model", ""),
        )
    if provider_name == "gemini" and (api_key or settings.gemini_api_key):
        return GeminiProvider(
            api_key=api_key or settings.gemini_api_key,
            model=preferences.get("model") or settings.gemini_model,
        )
    if provider_name == "ollama":
        return OllamaProvider(
            base_url=preferences.get("endpoint") or settings.ollama_base_url,
            model=preferences.get("model") or settings.ollama_model,
        )
    return NullProvider()


def provider_configuration(settings: Settings, preferences: dict | None = None) -> dict[str, str | bool]:
    preferences = preferences or {}
    provider_name = preferences.get("provider", settings.llm_provider).lower()
    model_defaults = {
        "openai": settings.openai_model,
        "anthropic": "",
        "gemini": settings.gemini_model,
        "ollama": settings.ollama_model,
        "openai_compatible": "",
        "template": "deterministic",
    }
    model = preferences.get("model") or model_defaults.get(provider_name, "deterministic")
    endpoint = preferences.get("endpoint") or (
        settings.ollama_base_url if provider_name == "ollama" else ""
    )

    if provider_name == "openai":
        key_configured = bool(preferences.get("api_key") or settings.openai_api_key)
    elif provider_name == "anthropic":
        key_configured = bool(preferences.get("api_key"))
    elif provider_name == "gemini":
        key_configured = bool(preferences.get("api_key") or settings.gemini_api_key)
    elif provider_name == "openai_compatible":
        key_configured = bool(preferences.get("api_key"))
    else:
        key_configured = False

    return {
        "provider": provider_name,
        "model": model,
        "endpoint": endpoint,
        "key_configured": key_configured,
        "account_key_configured": bool(preferences.get("api_key")),
    }


async def check_provider_health(settings: Settings, preferences: dict | None = None) -> dict[str, str | bool]:
    config = provider_configuration(settings, preferences)
    name = str(config["provider"])
    model = str(config["model"])
    provider = get_llm_provider(settings, preferences)

    if name == "template":
        return {
            "provider": name,
            "model": model,
            "configured": True,
            "healthy": True,
            "message": "Deterministic templates are ready; no external AI service is used.",
        }
    if name in {"openai", "anthropic", "gemini", "openai_compatible"} and not config["key_configured"]:
        return {
            "provider": name,
            "model": model,
            "configured": False,
            "healthy": False,
            "message": "Add this account's provider credential in AI Provider Settings.",
        }

    try:
        await provider.check_model()
    except LLMProviderError as exc:
        return {
            "provider": name,
            "model": model,
            "configured": True,
            "healthy": False,
            "message": str(exc),
        }

    return {
        "provider": name,
        "model": model,
        "configured": True,
        "healthy": True,
        "message": f"{name} model {model} is reachable.",
    }


async def generate_with_fallback_tracked(provider: LLMProvider, fn_name: str, *args: Any) -> tuple[Any, bool]:
    try:
        method = getattr(provider, fn_name)
        return await method(*args), True
    except LLMProviderError as exc:
        logger.warning("%s %s failed; using deterministic templates: %s", provider.name, fn_name, exc)
        fallback = NullProvider()
        method = getattr(fallback, fn_name)
        return await method(*args), False


async def generate_with_fallback(provider: LLMProvider, fn_name: str, *args: Any) -> Any:
    result, _used_primary = await generate_with_fallback_tracked(provider, fn_name, *args)
    return result

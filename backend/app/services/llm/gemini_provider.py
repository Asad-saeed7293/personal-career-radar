from __future__ import annotations

import json
import logging

import httpx
from pydantic import BaseModel, ValidationError

from app.services.llm.base import LLMProviderError
from app.services.llm.openai_provider import OpenAIProvider

_GEMINI_API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
logger = logging.getLogger(__name__)


class GeminiProvider(OpenAIProvider):
    name = "gemini"

    def __init__(self, api_key: str, model: str, timeout: float = 45.0):
        super().__init__(api_key=api_key, base_url="", model=model, timeout=timeout)

    async def _complete_json(self, system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> BaseModel:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{_GEMINI_API_BASE_URL}/models/{self.model}:generateContent",
                    headers={"x-goog-api-key": self.api_key},
                    json={
                        "systemInstruction": {"parts": [{"text": system_prompt}]},
                        "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
                        "generationConfig": {
                            "responseMimeType": "application/json",
                            "responseJsonSchema": schema.model_json_schema(),
                            "thinkingConfig": {"thinkingLevel": "low"},
                            "maxOutputTokens": 4096,
                        },
                    },
                )
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            logger.warning("Gemini request timed out")
            raise LLMProviderError("Gemini request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 429:
                message = "Gemini rate limit or free-tier quota reached (HTTP 429)."
            elif status in {401, 403}:
                message = f"Gemini rejected the API key or model access (HTTP {status})."
            elif status == 404:
                message = f"Gemini model '{self.model}' is unavailable for this API key or endpoint."
            elif status == 400:
                message = "Gemini rejected the request configuration (HTTP 400); verify the selected model and response schema."
            else:
                message = f"Gemini request failed (HTTP {status})."
            logger.warning("Gemini provider returned HTTP %s", status)
            raise LLMProviderError(message) from exc
        except httpx.HTTPError as exc:
            logger.warning("Gemini network request failed (%s)", type(exc).__name__)
            raise LLMProviderError("Could not reach the Gemini API.") from exc

        try:
            payload = response.json()
            candidates = payload.get("candidates")
            if not isinstance(candidates, list) or not candidates or not isinstance(candidates[0], dict):
                raise ValueError("Gemini response did not include a candidate.")
            content = candidates[0].get("content")
            if not isinstance(content, dict):
                raise ValueError("Gemini response candidate did not include content.")
            parts = content.get("parts")
            if not isinstance(parts, list):
                raise ValueError("Gemini response content did not include parts.")
            output = "".join(
                part.get("text", "")
                for part in parts
                if isinstance(part, dict) and isinstance(part.get("text"), str)
            )
            if not output:
                raise ValueError("Gemini response did not include text.")
            return schema.model_validate_json(output)
        except (ValueError, TypeError, AttributeError, json.JSONDecodeError, ValidationError) as exc:
            raise LLMProviderError("Gemini returned an invalid structured response.") from exc

    async def check_model(self) -> None:
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                response = await client.get(
                    f"{_GEMINI_API_BASE_URL}/models/{self.model}",
                    headers={"x-goog-api-key": self.api_key},
                )
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LLMProviderError("Gemini model check timed out.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 429:
                raise LLMProviderError("Gemini rate limit or free-tier quota reached (HTTP 429).") from exc
            if status in {401, 403}:
                raise LLMProviderError(f"Gemini rejected the API key or model access (HTTP {status}).") from exc
            if status == 404:
                raise LLMProviderError(f"Gemini model '{self.model}' is unavailable.") from exc
            raise LLMProviderError(f"Gemini model check failed (HTTP {status}).") from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError("Could not reach the Gemini API.") from exc
        try:
            model_info = response.json()
            methods = model_info.get("supportedGenerationMethods")
        except (ValueError, AttributeError) as exc:
            raise LLMProviderError("Gemini returned invalid model metadata.") from exc
        if isinstance(methods, list) and "generateContent" not in methods:
            raise LLMProviderError(
                f"Gemini model '{self.model}' does not support generateContent."
            )

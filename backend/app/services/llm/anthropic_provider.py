from __future__ import annotations

import json
import logging

import httpx
from pydantic import BaseModel, ValidationError

from app.services.llm.base import LLMProviderError
from app.services.llm.openai_provider import OpenAIProvider

logger = logging.getLogger(__name__)
_API_VERSION = "2023-06-01"


class AnthropicProvider(OpenAIProvider):
    name = "anthropic"

    def __init__(self, api_key: str, base_url: str, model: str, timeout: float = 30.0):
        super().__init__(api_key=api_key, base_url=base_url, model=model, timeout=timeout)

    async def _complete_json(self, system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> BaseModel:
        if not self.model:
            raise LLMProviderError("Select an available Claude model before generating content.")
        tool_name = "return_structured_result"
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/messages",
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": _API_VERSION,
                        "content-type": "application/json",
                    },
                    json={
                        "model": self.model,
                        "max_tokens": 4096,
                        "system": system_prompt,
                        "messages": [{"role": "user", "content": user_prompt}],
                        "tools": [{
                            "name": tool_name,
                            "description": "Return the requested structured response.",
                            "input_schema": schema.model_json_schema(),
                        }],
                        "tool_choice": {"type": "tool", "name": tool_name},
                    },
                )
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LLMProviderError("Anthropic request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 429:
                message = "Anthropic rate limit or quota reached (HTTP 429)."
            elif status in {401, 403}:
                message = f"Anthropic rejected the API key or model access (HTTP {status})."
            elif status == 404:
                message = f"Claude model '{self.model}' is unavailable."
            else:
                message = f"Anthropic request failed (HTTP {status})."
            logger.warning("Anthropic provider returned HTTP %s", status)
            raise LLMProviderError(message) from exc
        except httpx.HTTPError as exc:
            logger.warning("Anthropic network request failed (%s)", type(exc).__name__)
            raise LLMProviderError("Could not reach the Anthropic API.") from exc

        try:
            blocks = response.json().get("content", [])
            structured = next(
                block["input"]
                for block in blocks
                if isinstance(block, dict) and block.get("type") == "tool_use" and block.get("name") == tool_name
            )
            return schema.model_validate(structured)
        except (ValueError, TypeError, AttributeError, KeyError, StopIteration, ValidationError) as exc:
            raise LLMProviderError("Anthropic returned an invalid structured response.") from exc

    async def check_model(self) -> None:
        if not self.model:
            raise LLMProviderError("Choose a Claude model from the models available to this account.")
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(
                    f"{self.base_url}/models",
                    headers={"x-api-key": self.api_key, "anthropic-version": _API_VERSION},
                    params={"limit": 1000},
                )
                response.raise_for_status()
                payload = response.json()
                models = payload.get("data")
                if not isinstance(models, list):
                    raise ValueError("Missing model list")
                if not any(isinstance(model, dict) and model.get("id") == self.model for model in models):
                    raise LLMProviderError(f"Claude model '{self.model}' is not available to this account.")
        except httpx.TimeoutException as exc:
            raise LLMProviderError("Anthropic model check timed out.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 429:
                raise LLMProviderError("Anthropic rate limit or quota reached (HTTP 429).") from exc
            if status in {401, 403}:
                raise LLMProviderError(f"Anthropic rejected the API key (HTTP {status}).") from exc
            raise LLMProviderError(f"Anthropic model check failed (HTTP {status}).") from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError("Could not reach the Anthropic API.") from exc
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            raise LLMProviderError("Anthropic returned an invalid model list.") from exc

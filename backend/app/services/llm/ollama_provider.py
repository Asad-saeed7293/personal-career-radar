from __future__ import annotations

import json
import logging
from urllib.parse import urlsplit

import httpx
from pydantic import BaseModel, ValidationError

from app.services.llm.base import LLMProviderError
from app.services.llm.openai_provider import OpenAIProvider

logger = logging.getLogger(__name__)


class OllamaProvider(OpenAIProvider):
    name = "ollama"

    def __init__(self, base_url: str, model: str, timeout: float = 30.0):
        parsed = urlsplit(base_url)
        if parsed.scheme not in {"http", "https"} or parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Ollama endpoint must use localhost or a loopback IP address.")
        super().__init__(api_key="", base_url=base_url.rstrip("/"), model=model, timeout=timeout)

    def is_configured(self) -> bool:
        return True

    async def _complete_json(self, system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> BaseModel:
        try:
            async with httpx.AsyncClient(timeout=self.timeout) as client:
                response = await client.post(
                    f"{self.base_url}/api/generate",
                    json={
                        "model": self.model,
                        "system": system_prompt,
                        "prompt": user_prompt,
                        "stream": False,
                        "format": schema.model_json_schema(),
                        "options": {"temperature": 0},
                    },
                )
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            logger.warning("Ollama request timed out")
            raise LLMProviderError("Ollama request timed out.") from exc
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 404:
                raise LLMProviderError(
                    f"Ollama model '{self.model}' is unavailable. Install it yourself with `ollama pull {self.model}`."
                ) from exc
            raise LLMProviderError(f"Ollama request failed (HTTP {status}).") from exc
        except httpx.HTTPError as exc:
            logger.warning("Ollama network request failed (%s)", type(exc).__name__)
            raise LLMProviderError("Could not reach Ollama at the configured local endpoint.") from exc

        try:
            payload = response.json()
            return schema.model_validate(json.loads(payload["response"]))
        except (KeyError, TypeError, json.JSONDecodeError, ValidationError) as exc:
            raise LLMProviderError("Ollama returned an invalid structured response.") from exc

    async def check_model(self) -> None:
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LLMProviderError("Ollama did not respond within 5 seconds.") from exc
        except httpx.HTTPStatusError as exc:
            raise LLMProviderError(f"Ollama returned HTTP {exc.response.status_code}.") from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError(
                "Ollama is not reachable at the configured local endpoint. Start Ollama; no model was downloaded."
            ) from exc

        try:
            models = response.json().get("models", [])
            available = {model.get("name") for model in models if isinstance(model, dict)}
        except (TypeError, ValueError) as exc:
            raise LLMProviderError("Ollama returned an invalid model list.") from exc

        if self.model not in available and f"{self.model}:latest" not in available:
            raise LLMProviderError(
                f"Ollama is running, but model '{self.model}' is not installed. Install it yourself with "
                f"`ollama pull {self.model}`; the app will not download models."
            )

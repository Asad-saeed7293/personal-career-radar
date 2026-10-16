from __future__ import annotations

import json

import httpx
from pydantic import BaseModel, ValidationError

from app.models.discovery import Discovery
from app.models.mission import Mission
from app.services.llm.base import BriefingContent, LLMProviderError, MissionContent, RecapContent

_CHAT_COMPLETIONS_PATH = "/chat/completions"


class OpenAIProvider:
    name = "openai"

    def __init__(self, api_key: str, base_url: str, model: str, timeout: float = 20.0):
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.timeout = timeout

    def is_configured(self) -> bool:
        return bool(self.api_key)

    async def _complete_json(self, system_prompt: str, user_prompt: str, schema: type[BaseModel]) -> BaseModel:
        try:
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}{_CHAT_COMPLETIONS_PATH}",
                    headers={"Authorization": f"Bearer {self.api_key}"},
                    json={
                        "model": self.model,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": user_prompt},
                        ],
                        "response_format": {"type": "json_object"},
                    },
                    timeout=self.timeout,
                )
                response.raise_for_status()
        except httpx.TimeoutException as exc:
            raise LLMProviderError(f"{self.name} timed out: {exc}") from exc
        except httpx.HTTPStatusError as exc:
            raise LLMProviderError(f"{self.name} returned an error: {exc}") from exc
        except httpx.HTTPError as exc:
            raise LLMProviderError(f"{self.name} request failed: {exc}") from exc

        try:
            payload = response.json()
            content = payload["choices"][0]["message"]["content"]
            data = json.loads(content)
            return schema.model_validate(data)
        except (KeyError, IndexError, TypeError, json.JSONDecodeError, ValidationError) as exc:
            raise LLMProviderError(f"{self.name} returned an invalid response: {exc}") from exc

    async def generate_briefing(self, discoveries: list[Discovery]) -> BriefingContent:
        system_prompt = (
            "You are an AI learning assistant for a BI/data engineer. "
            "Reply with a single JSON object matching the requested schema. Never fabricate facts."
        )
        items_text = "\n".join(
            f"- [{d.category}] {d.title} (score={d.relevance_score}) {d.url}" for d in discoveries
        )
        user_prompt = (
            "Given these real discoveries, produce a daily briefing JSON object with keys: "
            "headline_summary, model_releases (list), repos_to_explore (list), papers (list), "
            "recommended_resource (string or null), concept_to_study, mission_suggestion, "
            "estimated_learning_time_minutes (int), low_priority_notes (list).\n\n"
            f"Discoveries:\n{items_text}"
        )
        result = await self._complete_json(system_prompt, user_prompt, BriefingContent)
        return result  # type: ignore[return-value]

    async def generate_mission(self, discovery: Discovery | None, context: dict) -> MissionContent:
        system_prompt = (
            "You are an AI learning assistant for a BI/data engineer. "
            "Reply with a single JSON object matching the requested schema."
        )
        subject = f"{discovery.title} ({discovery.url})" if discovery is not None else context.get("title", "")
        user_prompt = (
            "Design a 24-hour coding mission JSON object with keys: title, objective, use_case, "
            "prerequisites, required_tools (list), plan_steps (list), code_deliverables, "
            "tests_and_acceptance, acceptance_criteria (list), difficulty, estimated_hours (number), "
            "documentation_links (list), known_costs (string or null), portfolio_potential.\n\n"
            f"Subject: {subject}\nContext: {json.dumps(context)}"
        )
        result = await self._complete_json(system_prompt, user_prompt, MissionContent)
        return result  # type: ignore[return-value]

    async def generate_recap(self, mission: Mission) -> RecapContent:
        system_prompt = (
            "You are an AI learning assistant for a BI/data engineer. "
            "Reply with a single JSON object matching the requested schema."
        )
        user_prompt = (
            "Given this completed mission, produce a recap JSON object with keys: concept_recap, "
            "review_questions (exactly 5 strings), variation_exercise, next_steps.\n\n"
            f"Mission title: {mission.title}\nObjective: {mission.objective}\n"
            f"Completion notes: {mission.completion_notes or ''}"
        )
        result = await self._complete_json(system_prompt, user_prompt, RecapContent)
        return result  # type: ignore[return-value]

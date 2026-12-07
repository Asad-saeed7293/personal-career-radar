from __future__ import annotations

from typing import Protocol

from pydantic import BaseModel

from app.models.discovery import Discovery
from app.models.mission import Mission


class BriefingContent(BaseModel):
    headline_summary: str
    model_releases: list[str] = []
    repos_to_explore: list[str] = []
    papers: list[str] = []
    recommended_resource: str | None = None
    concept_to_study: str
    mission_suggestion: str
    estimated_learning_time_minutes: int
    low_priority_notes: list[str] = []


class MissionContent(BaseModel):
    title: str
    objective: str
    use_case: str
    prerequisites: str
    required_tools: list[str] = []
    plan_steps: list[str] = []
    code_deliverables: str
    tests_and_acceptance: str
    acceptance_criteria: list[str] = []
    difficulty: str
    estimated_hours: float
    documentation_links: list[str] = []
    known_costs: str | None = None
    portfolio_potential: str


class RecapContent(BaseModel):
    concept_recap: str
    review_questions: list[str]
    variation_exercise: str
    next_steps: str


class LLMProviderError(Exception):
    pass


class LLMProvider(Protocol):
    name: str

    def is_configured(self) -> bool: ...

    async def generate_briefing(self, discoveries: list[Discovery]) -> BriefingContent: ...

    async def generate_mission(self, discovery: Discovery | None, context: dict) -> MissionContent: ...

    async def generate_recap(self, mission: Mission) -> RecapContent: ...

    async def check_model(self) -> None: ...

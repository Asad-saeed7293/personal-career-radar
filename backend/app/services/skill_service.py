from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.discovery import Discovery
from app.models.mission import Mission
from app.models.skill import SkillAssessment
from app.repositories.skill_repo import SkillRepo
from app.schemas.skill_schemas import RoadmapResponse
from app.utils.timezone import now_utc

_LEVEL_ORDER = ["beginner", "developing", "competent", "proficient"]

_TOPIC_AREAS = [
    "LLMs, prompting, and structured outputs",
    "AI agents, tool calling, and MCP",
    "RAG, embeddings, and vector search",
    "Hugging Face models and open-source AI",
    "AI engineering, evaluation, and LLMOps",
    "AI automation and agent workflows",
    "AI-powered analytics, text-to-SQL, and BI automation",
    "Multimodal AI, speech, vision, and document intelligence",
]


def _advance_level(level: str) -> str:
    idx = _LEVEL_ORDER.index(level)
    return _LEVEL_ORDER[min(idx + 1, len(_LEVEL_ORDER) - 1)]


def _infer_skill_key(db: Session, mission: Mission) -> str:
    if mission.skill_tag:
        return mission.skill_tag
    if mission.discovery_id is not None:
        discovery = db.get(Discovery, mission.discovery_id)
        if discovery is not None:
            return discovery.category
    return "general"


class SkillService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = SkillRepo(db)

    def record_completion(self, mission: Mission) -> SkillAssessment:
        existing = self.db.execute(
            select(SkillAssessment).where(SkillAssessment.mission_id == mission.id).limit(1)
        ).scalar_one_or_none()
        if existing is not None:
            return existing

        key = _infer_skill_key(self.db, mission)
        name = key.replace("_", " ").title()
        skill = self.repo.get_or_create(name=name, category=key)

        previous_level = skill.level
        new_level = _advance_level(previous_level)
        skill.level = new_level
        skill.updated_at = now_utc()

        assessment = SkillAssessment(
            skill_id=skill.id,
            mission_id=mission.id,
            previous_level=previous_level,
            new_level=new_level,
            reason=f"Completed mission: {mission.title}",
            created_at=now_utc(),
        )
        self.repo.add_assessment(assessment)
        return assessment

    def generate_roadmap(self) -> RoadmapResponse:
        skills = self.repo.list_all()
        covered_categories = {s.category.lower() for s in skills if s.level != "beginner"}
        gaps = [
            topic
            for topic in _TOPIC_AREAS
            if not any(category in topic.lower() for category in covered_categories)
        ]

        thirty = gaps[:3] if gaps else ["Review and deepen your strongest current skill"]
        sixty = gaps[3:6] if len(gaps) > 3 else ["Build a portfolio project combining two existing skills"]
        ninety = gaps[6:] if len(gaps) > 6 else ["Explore an emerging AI technology relevant to BI/analytics"]

        return RoadmapResponse(thirty_day=thirty, sixty_day=sixty, ninety_day=ninety)

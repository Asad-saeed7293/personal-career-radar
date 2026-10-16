from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.skill import Skill, SkillAssessment
from app.utils.timezone import now_utc


class SkillRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create(self, name: str, category: str) -> Skill:
        skill = self.db.execute(select(Skill).where(Skill.name == name)).scalar_one_or_none()
        if skill:
            return skill
        skill = Skill(name=name, category=category, level="beginner", updated_at=now_utc())
        self.db.add(skill)
        self.db.flush()
        return skill

    def list_all(self) -> list[Skill]:
        return list(self.db.execute(select(Skill)).scalars().all())

    def add_assessment(self, assessment: SkillAssessment) -> SkillAssessment:
        self.db.add(assessment)
        return assessment

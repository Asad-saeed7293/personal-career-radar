from __future__ import annotations

from datetime import timedelta

from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.discovery import Discovery
from app.models.mission import AcceptanceCriterion, Mission
from app.models.skill import ReviewReminder
from app.repositories.mission_repo import MissionRepo
from app.schemas.mission_schemas import MissionCreate, MissionUpdate
from app.services.llm.provider_factory import generate_with_fallback, get_llm_provider
from app.services.skill_service import SkillService
from app.utils.timezone import compute_deadline, now_utc

_VALID_STATUSES = {"inbox", "ready", "in_progress", "blocked", "completed", "skipped"}
_REMINDER_OFFSETS_DAYS = (1, 7, 30)


class InvalidStatusError(Exception):
    pass


class MissionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = MissionRepo(db)

    async def create_from_discovery(self, discovery_id: int, size: str = "normal") -> Mission:
        discovery = self.db.get(Discovery, discovery_id)
        provider = get_llm_provider(get_settings())
        content = await generate_with_fallback(provider, "generate_mission", discovery, {"size": size})

        now = now_utc()
        mission = Mission(
            discovery_id=discovery_id,
            title=content.title,
            objective=content.objective,
            use_case=content.use_case,
            prerequisites=content.prerequisites,
            required_tools=content.required_tools,
            plan_steps=content.plan_steps,
            code_deliverables=content.code_deliverables,
            tests_and_acceptance=content.tests_and_acceptance,
            size=size,
            difficulty=content.difficulty,
            estimated_hours=content.estimated_hours,
            status="inbox",
            priority=0,
            created_at=now,
            deadline_at=compute_deadline(now),
            documentation_links=content.documentation_links,
            known_costs=content.known_costs,
            portfolio_potential=content.portfolio_potential,
            skill_tag=discovery.category if discovery is not None else None,
        )
        self.repo.add(mission)
        self.db.flush()
        for description in content.acceptance_criteria:
            self.repo.add_criterion(AcceptanceCriterion(mission_id=mission.id, description=description, is_met=False))
        self.db.commit()
        self.db.refresh(mission)
        return mission

    def create_manual(self, payload: MissionCreate) -> Mission:
        now = now_utc()
        mission = Mission(
            discovery_id=payload.discovery_id,
            title=payload.title,
            objective=payload.objective,
            use_case=payload.use_case,
            prerequisites=payload.prerequisites,
            required_tools=payload.required_tools,
            plan_steps=payload.plan_steps,
            code_deliverables=payload.code_deliverables,
            tests_and_acceptance=payload.tests_and_acceptance,
            size=payload.size,
            difficulty=payload.difficulty,
            estimated_hours=payload.estimated_hours,
            status="inbox",
            priority=payload.priority,
            created_at=now,
            deadline_at=compute_deadline(now),
            documentation_links=payload.documentation_links,
            known_costs=payload.known_costs,
            portfolio_potential=payload.portfolio_potential,
            skill_tag=payload.skill_tag,
        )
        self.repo.add(mission)
        self.db.flush()
        for description in payload.acceptance_criteria:
            self.repo.add_criterion(AcceptanceCriterion(mission_id=mission.id, description=description, is_met=False))
        self.db.commit()
        self.db.refresh(mission)
        return mission

    async def update_status(self, mission_id: int, new_status: str, completion_notes: str | None = None) -> Mission:
        if new_status not in _VALID_STATUSES:
            raise InvalidStatusError(new_status)

        mission = self.repo.get(mission_id)
        mission.status = new_status
        if completion_notes is not None:
            mission.completion_notes = completion_notes

        if new_status == "completed":
            SkillService(self.db).record_completion(mission)

            provider = get_llm_provider(get_settings())
            recap = await generate_with_fallback(provider, "generate_recap", mission)
            recap_text = (
                f"{mission.completion_notes or ''}\n\n"
                f"Recap: {recap.concept_recap}\n"
                f"Review questions: {'; '.join(recap.review_questions)}\n"
                f"Variation: {recap.variation_exercise}\n"
                f"Next steps: {recap.next_steps}"
            ).strip()
            mission.completion_notes = recap_text

            now = now_utc()
            for days in _REMINDER_OFFSETS_DAYS:
                self.repo.add_reminder(
                    ReviewReminder(
                        mission_id=mission.id,
                        due_at=now + timedelta(days=days),
                        question=recap.review_questions[0] if recap.review_questions else "Review this mission.",
                        is_done=False,
                    )
                )

        self.db.commit()
        self.db.refresh(mission)
        return mission

    def set_acceptance_criterion(self, criterion_id: int, is_met: bool) -> AcceptanceCriterion:
        criterion = self.repo.get_criterion(criterion_id)
        criterion.is_met = is_met
        self.db.commit()
        return criterion

    def log_time(self, mission_id: int, minutes: int) -> Mission:
        mission = self.repo.get(mission_id)
        mission.time_spent_minutes += minutes
        self.db.commit()
        return mission

    def update(self, mission_id: int, payload: MissionUpdate) -> Mission:
        mission = self.repo.get(mission_id)
        for key, value in payload.model_dump(exclude_unset=True).items():
            setattr(mission, key, value)
        self.db.commit()
        return mission

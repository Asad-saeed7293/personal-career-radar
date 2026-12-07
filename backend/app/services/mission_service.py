from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.discovery import Discovery
from app.models.mission import AcceptanceCriterion, Mission
from app.models.project import Project
from app.models.skill import ReviewReminder, SkillAssessment
from app.repositories.mission_repo import MissionRepo
from app.schemas.mission_schemas import MissionCreate, MissionUpdate
from app.services.llm.provider_factory import (
    generate_with_fallback,
    generate_with_fallback_tracked,
    get_llm_provider,
)
from app.services.skill_service import SkillService
from app.services.settings_service import SettingsService
from app.utils.timezone import compute_deadline, now_utc
from app.utils.url_safety import is_safe_external_url
from app.utils.errors import ApiError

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
        preferences = SettingsService(self.db).get_llm_preferences()
        provider = get_llm_provider(get_settings(), preferences)
        content, used_primary = await generate_with_fallback_tracked(
            provider,
            "generate_mission",
            discovery,
            {
                "size": size,
                "learner_background": [
                    f"{item['name']} (priority {item['priority']}, self-rating: {item['level']})"
                    for item in SettingsService(self.db).get_career_profile()["interests"]
                ],
                "daily_time_budget_minutes": SettingsService(self.db).get_career_profile()[
                    "daily_time_budget_minutes"
                ],
            },
        )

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
            generation_provider=provider.name if used_primary and provider.name != "template" else "template",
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
        linked_discovery = self.db.get(Discovery, payload.discovery_id) if payload.discovery_id is not None else None
        if payload.discovery_id is not None and linked_discovery is None:
            raise ValueError("The selected source discovery does not exist.")
        links = list(payload.documentation_links)
        source_url = payload.source_url or (linked_discovery.url if linked_discovery is not None else None)
        if source_url and not is_safe_external_url(source_url):
            raise ValueError("Source URL must be a public HTTP(S) URL.")
        if source_url and source_url not in links:
            links.insert(0, source_url)
        mission = Mission(
            discovery_id=payload.discovery_id,
            title=payload.title,
            objective=payload.outcome or payload.objective,
            use_case=payload.use_case,
            prerequisites=payload.prerequisites,
            required_tools=payload.required_tools,
            plan_steps=payload.plan_steps,
            code_deliverables=payload.code_deliverables,
            tests_and_acceptance=payload.tests_and_acceptance,
            size=payload.size,
            difficulty=payload.difficulty,
            estimated_hours=payload.estimated_hours,
            status=payload.status or "inbox",
            priority=payload.priority,
            created_at=now,
            deadline_at=payload.deadline_at or compute_deadline(now),
            documentation_links=links,
            known_costs=payload.known_costs,
            portfolio_potential=payload.portfolio_potential,
            skill_tag=payload.skill_tag,
            generation_provider="manual",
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
        if mission is None:
            raise ApiError(404, "not_found", "Task not found.")
        completion_already_recorded = self.db.execute(
            select(SkillAssessment.id).where(SkillAssessment.mission_id == mission.id).limit(1)
        ).first() is not None
        mission.status = new_status
        if completion_notes is not None and (new_status != "completed" or not completion_already_recorded):
            mission.completion_notes = completion_notes

        if new_status == "completed" and not completion_already_recorded:
            SkillService(self.db).record_completion(mission)

            preferences = SettingsService(self.db).get_llm_preferences()
            provider = get_llm_provider(get_settings(), preferences)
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
            existing_reminders = self.db.execute(
                select(func.count()).select_from(ReviewReminder).where(ReviewReminder.mission_id == mission.id)
            ).scalar_one()
            if existing_reminders == 0:
                for days in _REMINDER_OFFSETS_DAYS:
                    self.repo.add_reminder(
                        ReviewReminder(
                            mission_id=mission.id,
                            due_at=now + timedelta(days=days),
                            question=recap.review_questions[0] if recap.review_questions else "Review this mission.",
                            is_done=False,
                        )
                    )

            existing_project = self.db.execute(
                select(Project.id).where(Project.mission_id == mission.id).limit(1)
            ).first()
            if existing_project is None:
                self.db.add(
                    Project(
                        mission_id=mission.id,
                        title=mission.title,
                        description=mission.portfolio_potential or mission.objective,
                        repo_url=None,
                        tags=[mission.skill_tag] if mission.skill_tag else [],
                        created_at=now,
                    )
                )

        self.db.commit()
        self.db.refresh(mission)
        return mission

    def set_acceptance_criterion(self, mission_id: int, criterion_id: int, is_met: bool) -> AcceptanceCriterion:
        criterion = self.repo.get_criterion(criterion_id, mission_id)
        if criterion is None:
            raise ApiError(404, "not_found", "Acceptance criterion not found.")
        criterion.is_met = is_met
        self.db.commit()
        return criterion

    def log_time(self, mission_id: int, minutes: int) -> Mission:
        mission = self.repo.get(mission_id)
        if mission is None:
            raise ApiError(404, "not_found", "Task not found.")
        mission.time_spent_minutes += minutes
        self.db.commit()
        return mission

    def update(self, mission_id: int, payload: MissionUpdate) -> Mission:
        mission = self.repo.get(mission_id)
        if mission is None:
            raise ApiError(404, "not_found", "Task not found.")
        changes = payload.model_dump(exclude_unset=True)
        criteria = changes.pop("acceptance_criteria", None)
        for key, value in changes.items():
            setattr(mission, key, value)
        if criteria is not None:
            mission.acceptance_criteria.clear()
            mission.acceptance_criteria.extend(
                AcceptanceCriterion(description=description, is_met=False)
                for description in criteria
            )
        self.db.commit()
        self.db.refresh(mission)
        return mission

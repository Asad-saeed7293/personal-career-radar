from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.briefing import Briefing
from app.models.discovery import Discovery
from app.services.llm.base import LLMProvider
from app.services.llm.provider_factory import generate_with_fallback_tracked, get_llm_provider
from app.services.settings_service import SettingsService
from app.utils.timezone import now_utc, to_karachi

_TOP_N = 10


class BriefingService:
    def __init__(self, db: Session, provider: LLMProvider | None = None):
        self.db = db
        self._provider = provider

    def _resolve_provider(self) -> LLMProvider:
        if self._provider is not None:
            return self._provider
        preferences = SettingsService(self.db).get_llm_preferences()
        return get_llm_provider(get_settings(), preferences)

    def get_for_date(self, briefing_date) -> Briefing | None:
        return self.db.execute(
            select(Briefing).where(Briefing.briefing_date == briefing_date)
        ).scalar_one_or_none()

    def get_latest(self) -> Briefing | None:
        return self.db.execute(
            select(Briefing).order_by(Briefing.briefing_date.desc())
        ).scalars().first()

    async def generate_for_today(self, *, force: bool = False) -> Briefing:
        today = to_karachi(now_utc()).date()
        existing = self.get_for_date(today)
        if existing is not None and not force:
            return existing

        discoveries = list(
            self.db.execute(
                select(Discovery).order_by(Discovery.relevance_score.desc()).limit(_TOP_N)
            ).scalars().all()
        )

        provider = self._resolve_provider()
        content, used_primary = await generate_with_fallback_tracked(provider, "generate_briefing", discoveries)
        llm_used = used_primary and provider.name not in {"null", "template"}

        values = {
            "briefing_date": today,
            "generated_at": now_utc(),
            "headline_discovery_ids": [discoveries[0].id] if discoveries else [],
            "model_releases": content.model_releases,
            "repos_to_explore": content.repos_to_explore,
            "papers": content.papers,
            "recommended_resource": {"url": content.recommended_resource} if content.recommended_resource else None,
            "concept_to_study": content.concept_to_study,
            "mission_discovery_id": discoveries[0].id if discoveries else None,
            "low_priority_ids": [d.id for d in discoveries[5:8]],
            "llm_used": llm_used,
            "generation_provider": provider.name if llm_used else "template",
        }
        if existing is None:
            briefing = Briefing(**values)
            self.db.add(briefing)
        else:
            for field, value in values.items():
                setattr(existing, field, value)
            briefing = existing
        self.db.commit()
        self.db.refresh(briefing)
        return briefing

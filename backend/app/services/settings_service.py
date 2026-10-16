from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.discovery import Source
from app.models.settings import AppSetting
from app.schemas.settings_schemas import SettingsRead, SettingsUpdate
from app.services.llm.provider_factory import get_llm_provider
from app.utils.timezone import now_utc

_SCHEDULE_KEY = "schedule"
_SOURCES_KEY = "enabled_sources"


class SettingsService:
    def __init__(self, db: Session):
        self.db = db

    def _get_setting(self, key: str):
        row = self.db.get(AppSetting, key)
        return row.value if row else None

    def _set_setting(self, key: str, value) -> None:
        row = self.db.get(AppSetting, key)
        if row is None:
            self.db.add(AppSetting(key=key, value=value, updated_at=now_utc()))
        else:
            row.value = value
            row.updated_at = now_utc()

    def get_effective_schedule(self) -> tuple[int, int]:
        env = get_settings()
        override = self._get_setting(_SCHEDULE_KEY)
        if override:
            return override["hour"], override["minute"]
        return env.scheduler_hour, env.scheduler_minute

    def get_settings_read(self) -> SettingsRead:
        env = get_settings()
        provider = get_llm_provider(env)
        hour, minute = self.get_effective_schedule()

        override_sources = self._get_setting(_SOURCES_KEY)
        if override_sources is not None:
            enabled = override_sources
        else:
            enabled = list(
                self.db.execute(select(Source.slug).where(Source.enabled.is_(True))).scalars().all()
            )

        return SettingsRead(
            scheduler_hour=hour,
            scheduler_minute=minute,
            timezone=env.timezone,
            llm_configured=provider.is_configured() and provider.name != "null",
            enabled_source_slugs=enabled,
        )

    def update_settings(self, payload: SettingsUpdate) -> SettingsRead:
        if payload.scheduler_hour is not None or payload.scheduler_minute is not None:
            hour, minute = self.get_effective_schedule()
            self._set_setting(
                _SCHEDULE_KEY,
                {
                    "hour": payload.scheduler_hour if payload.scheduler_hour is not None else hour,
                    "minute": payload.scheduler_minute if payload.scheduler_minute is not None else minute,
                },
            )
        if payload.enabled_source_slugs is not None:
            self._set_setting(_SOURCES_KEY, payload.enabled_source_slugs)
        self.db.commit()
        return self.get_settings_read()

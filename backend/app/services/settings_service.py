from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.auth import UserSetting
from app.models.settings import AppSetting
from app.schemas.settings_schemas import CareerInterest, SettingsRead, SettingsUpdate
from app.services.career_profile import default_career_interests
from app.services.llm.provider_factory import get_llm_provider, provider_configuration
from app.utils.timezone import now_utc
from app.utils.secret_vault import decrypt_secret, encrypt_secret

_SCHEDULE_KEY = "schedule"
_SOURCES_KEY = "enabled_sources"
_LLM_KEY = "llm_provider"
_CAREER_PROFILE_KEY = "career_profile"
_AI_PREFERENCES_KEY = "ai_preferences"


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

    def _user_id(self) -> int | None:
        return self.db.info.get("user_id")

    def _get_user_setting(self, key: str) -> UserSetting | None:
        user_id = self._user_id()
        if user_id is None:
            return None
        return self.db.scalar(
            select(UserSetting).where(UserSetting.user_id == user_id, UserSetting.key == key)
        )

    def _set_user_setting(self, key: str, value: dict, credentials: dict | None = None) -> None:
        user_id = self._user_id()
        if user_id is None:
            self._set_setting(key, value)
            return
        row = self._get_user_setting(key)
        if row is None:
            row = UserSetting(
                user_id=user_id,
                key=key,
                value=value,
                encrypted_credentials=credentials or {},
                updated_at=now_utc(),
            )
            self.db.add(row)
            return
        row.value = value
        if credentials is not None:
            row.encrypted_credentials = credentials
        row.updated_at = now_utc()

    def get_effective_schedule(self) -> tuple[int, int]:
        env = get_settings()
        override = self._get_setting(_SCHEDULE_KEY)
        if override:
            return override["hour"], override["minute"]
        return env.scheduler_hour, env.scheduler_minute

    def get_llm_preferences(self) -> dict:
        user_setting = self._get_user_setting(_AI_PREFERENCES_KEY)
        saved = user_setting.value if user_setting else self._get_setting(_LLM_KEY) or {}
        env = get_settings()
        defaults = {
            "provider": env.llm_provider,
            "model": {
                "openai": env.openai_model,
                "anthropic": "claude-sonnet-4-6",
                "gemini": env.gemini_model,
                "ollama": env.ollama_model,
                "openai_compatible": "",
            }.get(env.llm_provider, "deterministic"),
            "endpoint": {
                "openai": env.openai_base_url,
                "anthropic": "https://api.anthropic.com/v1",
                "ollama": env.ollama_base_url,
            }.get(env.llm_provider, ""),
        }
        preferences = {**defaults, **saved}
        if user_setting:
            encrypted = user_setting.encrypted_credentials or {}
            provider = preferences["provider"]
            if isinstance(encrypted.get(provider), str):
                preferences["api_key"] = decrypt_secret(encrypted[provider])
        return preferences

    def get_settings_read(self) -> SettingsRead:
        env = get_settings()
        preferences = self.get_llm_preferences()
        provider = get_llm_provider(env, preferences)
        provider_info = provider_configuration(env, preferences)
        hour, minute = self.get_effective_schedule()

        override_sources = self._get_setting(_SOURCES_KEY)
        from app.services.discovery_service import default_collectors

        available_sources = [collector.slug for collector in default_collectors()]
        if override_sources is not None:
            enabled = override_sources
        else:
            enabled = available_sources
        profile_row = self._get_user_setting(_CAREER_PROFILE_KEY)
        profile = profile_row.value if profile_row else (self._get_setting(_CAREER_PROFILE_KEY) or {})

        return SettingsRead(
            scheduler_hour=hour,
            scheduler_minute=minute,
            timezone=env.timezone,
            provider=str(provider_info["provider"]),
            model=str(provider_info["model"]),
            endpoint=str(provider_info["endpoint"]),
            key_configured=bool(provider_info["key_configured"]),
            account_key_configured=bool(preferences.get("api_key")),
            llm_configured=provider.is_configured() and provider.name != "template",
            enabled_source_slugs=enabled,
            available_source_slugs=available_sources,
            career_interests=[
                CareerInterest.model_validate(item)
                for item in profile.get("interests", default_career_interests())
            ],
            daily_time_budget_minutes=profile.get("daily_time_budget_minutes", 45),
        )

    def get_career_profile(self) -> dict:
        profile_row = self._get_user_setting(_CAREER_PROFILE_KEY)
        profile = profile_row.value if profile_row else (self._get_setting(_CAREER_PROFILE_KEY) or {})
        return {
            "interests": profile.get("interests", default_career_interests()),
            "daily_time_budget_minutes": profile.get("daily_time_budget_minutes", 45),
        }

    def get_enabled_source_override(self) -> list[str] | None:
        return self._get_setting(_SOURCES_KEY)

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
        if payload.career_interests is not None or payload.daily_time_budget_minutes is not None:
            profile = self.get_career_profile()
            profile["interests"] = (
                [interest.model_dump() for interest in payload.career_interests]
                if payload.career_interests is not None
                else profile["interests"]
            )
            if payload.daily_time_budget_minutes is not None:
                profile["daily_time_budget_minutes"] = payload.daily_time_budget_minutes
            self._set_user_setting(_CAREER_PROFILE_KEY, profile)
        if (
            payload.provider is not None
            or payload.model is not None
            or payload.endpoint is not None
            or payload.api_key is not None
            or payload.remove_api_key
        ):
            current = self.get_llm_preferences()
            provider = payload.provider or current["provider"]
            default_models = {
                "openai": get_settings().openai_model,
                "anthropic": "claude-sonnet-4-6",
                "gemini": get_settings().gemini_model,
                "ollama": get_settings().ollama_model,
                "openai_compatible": "",
                "template": "deterministic",
            }
            updated = {
                "provider": provider,
                "model": payload.model or (
                    default_models[provider] if payload.provider is not None else current["model"]
                ),
                "endpoint": payload.endpoint
                if payload.endpoint is not None
                else current["endpoint"]
                if provider == current["provider"]
                else {
                    "openai": get_settings().openai_base_url,
                    "anthropic": "https://api.anthropic.com/v1",
                    "ollama": get_settings().ollama_base_url,
                    "openai_compatible": "",
                }.get(provider, ""),
            }
            if self._user_id() is None:
                self._set_setting(_LLM_KEY, updated)
            else:
                setting = self._get_user_setting(_AI_PREFERENCES_KEY)
                credentials = dict(setting.encrypted_credentials) if setting else {}
                if payload.api_key is not None:
                    credentials[provider] = encrypt_secret(payload.api_key)
                if payload.remove_api_key:
                    credentials.pop(provider, None)
                self._set_user_setting(_AI_PREFERENCES_KEY, updated, credentials)
        self.db.commit()
        return self.get_settings_read()

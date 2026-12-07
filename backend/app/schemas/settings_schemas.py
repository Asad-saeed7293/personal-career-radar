from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CareerInterest(BaseModel):
    name: str = Field(min_length=1, max_length=64)
    level: Literal["not_assessed", "beginner", "developing", "competent", "proficient"] = "not_assessed"
    priority: int = Field(default=3, ge=1, le=5)

    @field_validator("name")
    @classmethod
    def strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Interest name cannot be empty.")
        return value


class SettingsRead(BaseModel):
    scheduler_hour: int
    scheduler_minute: int
    timezone: str
    provider: str
    model: str
    endpoint: str
    key_configured: bool
    account_key_configured: bool
    llm_configured: bool
    enabled_source_slugs: list[str]
    available_source_slugs: list[str]
    career_interests: list[CareerInterest]
    daily_time_budget_minutes: int


class SettingsUpdate(BaseModel):
    scheduler_hour: int | None = Field(default=None, ge=0, le=23)
    scheduler_minute: int | None = Field(default=None, ge=0, le=59)
    enabled_source_slugs: list[str] | None = None
    provider: Literal["template", "openai", "anthropic", "gemini", "ollama", "openai_compatible"] | None = None
    model: str | None = Field(default=None, min_length=1, max_length=128)
    endpoint: str | None = Field(default=None, max_length=512)
    api_key: str | None = Field(default=None, min_length=1, max_length=4096)
    remove_api_key: bool = False
    career_interests: list[CareerInterest] | None = Field(default=None, max_length=30)
    daily_time_budget_minutes: int | None = Field(default=None, ge=10, le=480)

    @field_validator("enabled_source_slugs")
    @classmethod
    def validate_sources(cls, value: list[str] | None) -> list[str] | None:
        if value is None:
            return None
        allowed = {
            "hacker_news", "arxiv", "github", "huggingface", "openai_news",
            "google_ai_blog", "power_bi_blog", "fabric_blog", "dbt_blog", "azure_blog",
            "changelog_podcast", "talkpython_podcast",
        }
        unknown = set(value) - allowed
        if unknown:
            raise ValueError("Unknown research source selected.")
        return list(dict.fromkeys(value))

    @field_validator("career_interests")
    @classmethod
    def validate_career_interests(cls, value: list[CareerInterest] | None) -> list[CareerInterest] | None:
        if value is None:
            return None
        names = [interest.name.casefold() for interest in value]
        if len(names) != len(set(names)):
            raise ValueError("Career interests must have unique names.")
        return value

    @field_validator("model")
    @classmethod
    def strip_model(cls, value: str | None) -> str | None:
        return value.strip() if value is not None else None

    @field_validator("endpoint")
    @classmethod
    def validate_local_ollama_endpoint(cls, value: str | None) -> str | None:
        if value is None:
            return None
        from urllib.parse import urlsplit

        from app.utils.url_safety import is_safe_external_url

        parsed = urlsplit(value)
        if parsed.scheme not in {"http", "https"} or not parsed.hostname:
            raise ValueError("Provider endpoint must be an absolute HTTP(S) URL.")
        if parsed.username is not None or parsed.password is not None or parsed.query or parsed.fragment:
            raise ValueError("Provider endpoint cannot contain credentials, query parameters, or fragments.")
        if value.lower().startswith("http://") and parsed.hostname not in {"localhost", "127.0.0.1", "::1"}:
            raise ValueError("Non-local provider endpoints must use HTTPS.")
        if parsed.scheme == "https" and not is_safe_external_url(value):
            raise ValueError("HTTPS provider endpoints must use a public host.")
        return value.rstrip("/")


class SchedulerRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_name: str
    started_at: datetime
    finished_at: datetime | None
    status: str
    detail: str | None


class AIProviderHealthRead(BaseModel):
    provider: str
    model: str
    configured: bool
    healthy: bool
    message: str

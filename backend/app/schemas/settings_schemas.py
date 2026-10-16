from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SettingsRead(BaseModel):
    scheduler_hour: int
    scheduler_minute: int
    timezone: str
    llm_configured: bool
    enabled_source_slugs: list[str]


class SettingsUpdate(BaseModel):
    scheduler_hour: int | None = None
    scheduler_minute: int | None = None
    enabled_source_slugs: list[str] | None = None


class SchedulerRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    job_name: str
    started_at: datetime
    finished_at: datetime | None
    status: str
    detail: str | None

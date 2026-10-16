from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ProjectRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mission_id: int | None
    title: str
    description: str
    repo_url: str | None
    tags: list[str]
    created_at: datetime


class ProjectCreate(BaseModel):
    mission_id: int | None = None
    title: str
    description: str
    repo_url: str | None = None
    tags: list[str] = []

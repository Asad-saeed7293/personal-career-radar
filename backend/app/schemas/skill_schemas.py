from datetime import datetime

from pydantic import BaseModel, ConfigDict


class SkillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    category: str
    level: str
    updated_at: datetime


class RoadmapResponse(BaseModel):
    thirty_day: list[str]
    sixty_day: list[str]
    ninety_day: list[str]


class ReminderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    mission_id: int
    due_at: datetime
    question: str
    is_done: bool

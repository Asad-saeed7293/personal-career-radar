from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class BriefingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    briefing_date: date
    generated_at: datetime
    headline_discovery_ids: list[int]
    model_releases: list[str]
    repos_to_explore: list[str]
    papers: list[str]
    recommended_resource: dict | None
    concept_to_study: str
    mission_discovery_id: int | None
    low_priority_ids: list[int]
    llm_used: bool
    generation_provider: str

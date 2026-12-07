from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class AcceptanceCriterionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    description: str
    is_met: bool


class MissionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    discovery_id: int | None
    title: str
    objective: str
    use_case: str
    prerequisites: str
    required_tools: list[str]
    plan_steps: list[str]
    code_deliverables: str
    tests_and_acceptance: str
    size: str
    difficulty: str
    estimated_hours: float
    status: str
    priority: int
    created_at: datetime
    deadline_at: datetime
    scheduled_for: datetime | None
    time_spent_minutes: int
    completion_notes: str | None
    documentation_links: list[str]
    known_costs: str | None
    portfolio_potential: str | None
    skill_tag: str | None
    generation_provider: str
    acceptance_criteria: list[AcceptanceCriterionRead] = []
    discovery: "MissionDiscoveryRead | None" = None


class MissionDiscoveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    url: str
    category: str
    published_at: datetime | None


class MissionCreate(BaseModel):
    discovery_id: int | None = None
    title: str
    objective: str
    use_case: str
    prerequisites: str = ""
    required_tools: list[str] = []
    plan_steps: list[str] = []
    code_deliverables: str = ""
    tests_and_acceptance: str = ""
    size: str = "normal"
    difficulty: str = "medium"
    estimated_hours: float = 3.0
    priority: int = 0
    documentation_links: list[str] = []
    known_costs: str | None = None
    portfolio_potential: str | None = None
    skill_tag: str | None = None
    acceptance_criteria: list[str] = []
    outcome: str | None = None
    estimated_minutes: int | None = Field(default=None, ge=5, le=480)
    deadline_at: datetime | None = None
    status: Literal["inbox", "in_progress", "skipped"] | None = None
    completion_notes: str | None = None
    source_url: str | None = Field(default=None, max_length=1024)
    recommended_action: str | None = Field(default=None, max_length=32)

    @model_validator(mode="after")
    def require_source_url(self):
        if self.source_url is not None:
            from app.utils.url_safety import is_safe_external_url

            if not is_safe_external_url(self.source_url):
                raise ValueError("Source URL must be a public HTTP(S) URL.")
        return self

    @field_validator("deadline_at")
    @classmethod
    def require_future_deadline(cls, value: datetime | None) -> datetime | None:
        if value is not None:
            from app.utils.timezone import now_utc

            now = now_utc()
            compare_value = value if value.tzinfo is not None else value.replace(tzinfo=now.tzinfo)
            if compare_value <= now:
                raise ValueError("Task deadline must be in the future.")
        return value


class MissionUpdate(BaseModel):
    title: str | None = None
    objective: str | None = None
    use_case: str | None = None
    prerequisites: str | None = None
    required_tools: list[str] | None = None
    plan_steps: list[str] | None = None
    code_deliverables: str | None = None
    tests_and_acceptance: str | None = None
    priority: int | None = None
    estimated_hours: float | None = Field(default=None, gt=0, le=80)
    deadline_at: datetime | None = None
    scheduled_for: datetime | None = None
    completion_notes: str | None = None
    acceptance_criteria: list[str] | None = None


class StatusUpdateRequest(BaseModel):
    status: str
    completion_notes: str | None = None

    @model_validator(mode="after")
    def require_completion_evidence(self):
        if self.status == "completed" and not (self.completion_notes or "").strip():
            raise ValueError("Completion evidence is required before completing a mission.")
        return self


class CriterionUpdateRequest(BaseModel):
    is_met: bool


class TimeLogRequest(BaseModel):
    minutes: int


class FromDiscoveryRequest(BaseModel):
    size: str = "normal"

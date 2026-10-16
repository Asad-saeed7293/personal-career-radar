from datetime import datetime

from pydantic import BaseModel, ConfigDict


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
    acceptance_criteria: list[AcceptanceCriterionRead] = []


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


class MissionUpdate(BaseModel):
    title: str | None = None
    objective: str | None = None
    priority: int | None = None
    scheduled_for: datetime | None = None
    completion_notes: str | None = None


class StatusUpdateRequest(BaseModel):
    status: str
    completion_notes: str | None = None


class CriterionUpdateRequest(BaseModel):
    is_met: bool


class TimeLogRequest(BaseModel):
    minutes: int


class FromDiscoveryRequest(BaseModel):
    size: str = "normal"

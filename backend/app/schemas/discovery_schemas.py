from datetime import datetime

from pydantic import BaseModel, ConfigDict, model_validator


class DiscoveryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    external_id: str | None
    title: str
    url: str
    category: str
    published_at: datetime | None
    first_seen_at: datetime
    last_seen_at: datetime
    summary: str
    relevance_score: float
    score_breakdown: dict
    implementation_potential: str
    is_bookmarked: bool = False
    is_read: bool = False
    is_dismissed: bool = False
    source_slug: str | None = None
    repository_language: str | None = None
    repository_stars: int | None = None
    repository_activity_at: datetime | None = None
    repository_owner: str | None = None
    repository_forks: int | None = None
    repository_license: str | None = None
    repository_topics: list[str] = []
    career_relevance_score: int = 0
    career_relevance_reason: str = ""
    matched_interests: list[str] = []
    recommended_action: str = "Read"
    estimated_learning_minutes: int = 15
    age_label: str = "Publication date unavailable"
    is_stale: bool = True


class DiscoveryListResponse(BaseModel):
    items: list[DiscoveryRead]
    total: int
    page: int
    page_size: int


class DiscoveryFilters(BaseModel):
    category: str | None = None
    source_slug: str | None = None
    domain: str | None = None
    min_score: float | None = None
    search: str | None = None
    sort: str = "score"
    bookmarked_only: bool = False
    unread_only: bool = False
    include_dismissed: bool = False


class DiscoveryStateUpdate(BaseModel):
    is_bookmarked: bool | None = None
    is_read: bool | None = None
    is_dismissed: bool | None = None

    @model_validator(mode="after")
    def require_state_change(self):
        if self.is_bookmarked is None and self.is_read is None and self.is_dismissed is None:
            raise ValueError("At least one discovery state field must be provided.")
        return self


class SourceRunSummary(BaseModel):
    source_slug: str
    status: str
    items_found: int
    items_new: int
    error_message: str | None = None


class RefreshSummary(BaseModel):
    runs: list[SourceRunSummary]
    total_new: int


class SourceRunRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_id: int
    source_slug: str | None = None
    started_at: datetime
    finished_at: datetime | None
    status: str
    items_found: int
    items_new: int
    error_message: str | None

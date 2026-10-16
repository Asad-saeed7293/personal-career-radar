from datetime import datetime

from pydantic import BaseModel, ConfigDict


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


class DiscoveryListResponse(BaseModel):
    items: list[DiscoveryRead]
    total: int
    page: int
    page_size: int


class DiscoveryFilters(BaseModel):
    category: str | None = None
    source_slug: str | None = None
    min_score: float | None = None
    search: str | None = None
    sort: str = "score"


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
    started_at: datetime
    finished_at: datetime | None
    status: str
    items_found: int
    items_new: int
    error_message: str | None

from fastapi import Query

from app.schemas.discovery_schemas import DiscoveryFilters


def pagination_params(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
) -> tuple[int, int]:
    return page, page_size


def discovery_filters(
    category: str | None = Query(None),
    source_slug: str | None = Query(None),
    domain: str | None = Query(None, pattern="^(bi|ai)$"),
    min_score: float | None = Query(None),
    search: str | None = Query(None),
    sort: str = Query("score"),
    bookmarked_only: bool = Query(False),
    unread_only: bool = Query(False),
    include_dismissed: bool = Query(False),
) -> DiscoveryFilters:
    return DiscoveryFilters(
        category=category,
        source_slug=source_slug,
        domain=domain,
        min_score=min_score,
        search=search,
        sort=sort,
        bookmarked_only=bookmarked_only,
        unread_only=unread_only,
        include_dismissed=include_dismissed,
    )

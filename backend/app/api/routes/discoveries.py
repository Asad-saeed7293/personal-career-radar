from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import discovery_filters, pagination_params
from app.api.deps_auth import require_current_user
from app.database import get_db
from app.repositories.discovery_repo import DiscoveryRepo
from app.models.auth import UserDiscoveryState
from app.models.discovery import SourceRun
from app.models.discovery import Source
from app.schemas.discovery_schemas import (
    DiscoveryFilters,
    DiscoveryListResponse,
    DiscoveryRead,
    DiscoveryStateUpdate,
    RefreshSummary,
    SourceRunRead,
)
from sqlalchemy import select
from app.services.collectors.base import Collector
from app.services.discovery_service import default_collectors, run_discovery_refresh
from app.services.settings_service import SettingsService
from app.services.career_profile import career_match
from app.utils.html_text import html_to_text
from app.utils.errors import ApiError

router = APIRouter(dependencies=[Depends(require_current_user)])


def _discovery_read(discovery, db: Session) -> DiscoveryRead:
    result = DiscoveryRead.model_validate(discovery)
    interests = SettingsService(db).get_career_profile()["interests"]
    update = {**career_match(discovery, interests), "summary": html_to_text(result.summary)}
    user_id = db.info.get("user_id")
    if user_id is not None:
        state = db.scalar(
            select(UserDiscoveryState).where(
                UserDiscoveryState.user_id == user_id,
                UserDiscoveryState.discovery_id == discovery.id,
            )
        )
        update.update(
            is_bookmarked=state.is_bookmarked if state else False,
            is_read=state.is_read if state else False,
            is_dismissed=state.is_dismissed if state else False,
        )
    return result.model_copy(update=update)


def get_collectors() -> list[Collector]:
    return default_collectors()


@router.get("/discoveries", response_model=DiscoveryListResponse)
def list_discoveries(
    pagination: tuple[int, int] = Depends(pagination_params),
    filters: DiscoveryFilters = Depends(discovery_filters),
    db: Session = Depends(get_db),
) -> DiscoveryListResponse:
    page, page_size = pagination
    repo = DiscoveryRepo(db)
    interests = SettingsService(db).get_career_profile()["interests"]
    items, total = repo.list(filters, page, page_size, interests)
    return DiscoveryListResponse(
        items=[_discovery_read(item, db) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/discoveries/{discovery_id}", response_model=DiscoveryRead)
def get_discovery(discovery_id: int, db: Session = Depends(get_db)) -> DiscoveryRead:
    repo = DiscoveryRepo(db)
    discovery = repo.get(discovery_id)
    if discovery is None:
        raise ApiError(404, "not_found", "Discovery not found")
    return _discovery_read(discovery, db)


@router.patch("/discoveries/{discovery_id}/state", response_model=DiscoveryRead)
def update_discovery_state(
    discovery_id: int,
    payload: DiscoveryStateUpdate,
    db: Session = Depends(get_db),
) -> DiscoveryRead:
    repo = DiscoveryRepo(db)
    discovery = repo.get(discovery_id)
    if discovery is None:
        raise ApiError(404, "not_found", "Discovery not found")
    user_id = db.info.get("user_id")
    if user_id is None:
        if payload.is_bookmarked is not None:
            discovery.is_bookmarked = payload.is_bookmarked
        if payload.is_read is not None:
            discovery.is_read = payload.is_read
        if payload.is_dismissed is not None:
            discovery.is_dismissed = payload.is_dismissed
    else:
        state = db.scalar(
            select(UserDiscoveryState).where(
                UserDiscoveryState.user_id == user_id,
                UserDiscoveryState.discovery_id == discovery.id,
            )
        )
        if state is None:
            state = UserDiscoveryState(user_id=user_id, discovery_id=discovery.id)
            db.add(state)
        if payload.is_bookmarked is not None:
            state.is_bookmarked = payload.is_bookmarked
        if payload.is_read is not None:
            state.is_read = payload.is_read
        if payload.is_dismissed is not None:
            state.is_dismissed = payload.is_dismissed
    db.commit()
    db.refresh(discovery)
    return _discovery_read(discovery, db)


@router.post("/discoveries/refresh", response_model=RefreshSummary)
async def refresh_discoveries(
    db: Session = Depends(get_db),
    collectors: list[Collector] = Depends(get_collectors),
) -> RefreshSummary:
    enabled_sources = SettingsService(db).get_enabled_source_override()
    if enabled_sources is not None:
        collectors = [collector for collector in collectors if collector.slug in enabled_sources]
    return await run_discovery_refresh(db, collectors=collectors)


@router.get("/source-runs", response_model=list[SourceRunRead])
def list_source_runs(db: Session = Depends(get_db)) -> list[SourceRunRead]:
    rows = db.execute(
        select(SourceRun, Source.slug)
        .join(Source, SourceRun.source_id == Source.id)
        .order_by(SourceRun.started_at.desc())
        .limit(50)
    ).all()
    return [
        SourceRunRead.model_validate(run).model_copy(update={"source_slug": slug})
        for run, slug in rows
    ]

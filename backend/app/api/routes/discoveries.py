from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import discovery_filters, pagination_params
from app.database import get_db
from app.repositories.discovery_repo import DiscoveryRepo
from app.models.discovery import SourceRun
from app.schemas.discovery_schemas import (
    DiscoveryFilters,
    DiscoveryListResponse,
    DiscoveryRead,
    RefreshSummary,
    SourceRunRead,
)
from sqlalchemy import select
from app.services.collectors.base import Collector
from app.services.discovery_service import default_collectors, run_discovery_refresh
from app.utils.errors import ApiError

router = APIRouter()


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
    items, total = repo.list(filters, page, page_size)
    return DiscoveryListResponse(
        items=[DiscoveryRead.model_validate(item) for item in items],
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
    return DiscoveryRead.model_validate(discovery)


@router.post("/discoveries/refresh", response_model=RefreshSummary)
async def refresh_discoveries(
    db: Session = Depends(get_db),
    collectors: list[Collector] = Depends(get_collectors),
) -> RefreshSummary:
    return await run_discovery_refresh(db, collectors=collectors)


@router.get("/source-runs", response_model=list[SourceRunRead])
def list_source_runs(db: Session = Depends(get_db)) -> list[SourceRunRead]:
    runs = db.execute(select(SourceRun).order_by(SourceRun.started_at.desc()).limit(50)).scalars().all()
    return [SourceRunRead.model_validate(run) for run in runs]

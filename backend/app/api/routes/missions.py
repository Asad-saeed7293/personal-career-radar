from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories.mission_repo import MissionRepo
from app.schemas.mission_schemas import (
    CriterionUpdateRequest,
    FromDiscoveryRequest,
    MissionCreate,
    MissionRead,
    MissionUpdate,
    StatusUpdateRequest,
    TimeLogRequest,
)
from app.services.mission_service import InvalidStatusError, MissionService
from app.utils.errors import ApiError

from app.api.deps_auth import require_current_user


router = APIRouter(dependencies=[Depends(require_current_user)])


@router.get("/missions", response_model=list[MissionRead])
def list_missions(db: Session = Depends(get_db)) -> list[MissionRead]:
    repo = MissionRepo(db)
    return [MissionRead.model_validate(mission) for mission in repo.list_all()]


@router.post("/missions", response_model=MissionRead)
def create_mission(payload: MissionCreate, db: Session = Depends(get_db)) -> MissionRead:
    try:
        mission = MissionService(db).create_manual(payload)
    except ValueError as exc:
        raise ApiError(400, "invalid_mission_source", str(exc)) from exc
    return MissionRead.model_validate(mission)


@router.get("/missions/{mission_id}", response_model=MissionRead)
def get_mission(mission_id: int, db: Session = Depends(get_db)) -> MissionRead:
    repo = MissionRepo(db)
    mission = repo.get(mission_id)
    if mission is None:
        raise ApiError(404, "not_found", "Mission not found")
    return MissionRead.model_validate(mission)


@router.patch("/missions/{mission_id}", response_model=MissionRead)
def update_mission(mission_id: int, payload: MissionUpdate, db: Session = Depends(get_db)) -> MissionRead:
    mission = MissionService(db).update(mission_id, payload)
    return MissionRead.model_validate(mission)


@router.post("/missions/{mission_id}/status", response_model=MissionRead)
async def update_status(mission_id: int, payload: StatusUpdateRequest, db: Session = Depends(get_db)) -> MissionRead:
    service = MissionService(db)
    try:
        mission = await service.update_status(mission_id, payload.status, payload.completion_notes)
    except InvalidStatusError as exc:
        raise ApiError(400, "invalid_status", f"'{exc}' is not a valid mission status") from exc
    return MissionRead.model_validate(mission)


@router.post("/missions/{mission_id}/criteria/{criterion_id}", response_model=MissionRead)
def update_criterion(
    mission_id: int, criterion_id: int, payload: CriterionUpdateRequest, db: Session = Depends(get_db)
) -> MissionRead:
    service = MissionService(db)
    service.set_acceptance_criterion(mission_id, criterion_id, payload.is_met)
    repo = MissionRepo(db)
    mission = repo.get(mission_id)
    if mission is None:
        raise ApiError(404, "not_found", "Mission not found")
    return MissionRead.model_validate(mission)


@router.post("/missions/{mission_id}/time", response_model=MissionRead)
def log_time(mission_id: int, payload: TimeLogRequest, db: Session = Depends(get_db)) -> MissionRead:
    mission = MissionService(db).log_time(mission_id, payload.minutes)
    return MissionRead.model_validate(mission)


@router.post("/missions/from-discovery/{discovery_id}", response_model=MissionRead)
async def create_from_discovery(
    discovery_id: int, payload: FromDiscoveryRequest, db: Session = Depends(get_db)
) -> MissionRead:
    mission = await MissionService(db).create_from_discovery(discovery_id, payload.size)
    return MissionRead.model_validate(mission)

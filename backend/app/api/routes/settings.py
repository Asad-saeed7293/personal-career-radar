from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.settings import SchedulerRun
from app.schemas.settings_schemas import SchedulerRunRead, SettingsRead, SettingsUpdate
from app.services.settings_service import SettingsService

router = APIRouter()


@router.get("/settings", response_model=SettingsRead)
def get_app_settings(db: Session = Depends(get_db)) -> SettingsRead:
    return SettingsService(db).get_settings_read()


@router.put("/settings", response_model=SettingsRead)
def update_app_settings(payload: SettingsUpdate, db: Session = Depends(get_db)) -> SettingsRead:
    return SettingsService(db).update_settings(payload)


@router.get("/settings/scheduler-runs", response_model=list[SchedulerRunRead])
def list_scheduler_runs(db: Session = Depends(get_db)) -> list[SchedulerRunRead]:
    runs = db.execute(select(SchedulerRun).order_by(SchedulerRun.started_at.desc())).scalars().all()
    return [SchedulerRunRead.model_validate(run) for run in runs]

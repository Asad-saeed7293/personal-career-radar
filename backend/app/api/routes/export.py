from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.discovery import Discovery
from app.models.mission import Mission
from app.models.project import Project
from app.models.skill import Skill
from app.schemas.discovery_schemas import DiscoveryRead
from app.schemas.mission_schemas import MissionRead
from app.schemas.project_schemas import ProjectRead
from app.schemas.skill_schemas import SkillRead

from app.api.deps_auth import require_current_user


router = APIRouter(dependencies=[Depends(require_current_user)])


@router.get("/export")
def export_data(
    start_date: datetime | None = Query(None),
    end_date: datetime | None = Query(None),
    db: Session = Depends(get_db),
) -> dict:
    discovery_query = select(Discovery)
    mission_query = select(Mission)
    if start_date is not None:
        discovery_query = discovery_query.where(Discovery.first_seen_at >= start_date)
        mission_query = mission_query.where(Mission.created_at >= start_date)
    if end_date is not None:
        discovery_query = discovery_query.where(Discovery.first_seen_at <= end_date)
        mission_query = mission_query.where(Mission.created_at <= end_date)

    discoveries = db.execute(discovery_query).scalars().all()
    missions = db.execute(mission_query).scalars().all()
    skills = db.execute(select(Skill)).scalars().all()
    projects = db.execute(select(Project)).scalars().all()

    return {
        "discoveries": [DiscoveryRead.model_validate(d).model_dump(mode="json") for d in discoveries],
        "missions": [MissionRead.model_validate(m).model_dump(mode="json") for m in missions],
        "skills": [SkillRead.model_validate(s).model_dump(mode="json") for s in skills],
        "projects": [ProjectRead.model_validate(p).model_dump(mode="json") for p in projects],
    }

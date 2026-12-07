from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.project import Project
from app.schemas.project_schemas import ProjectCreate, ProjectRead
from app.utils.timezone import now_utc

from app.api.deps_auth import require_current_user


router = APIRouter(dependencies=[Depends(require_current_user)])


@router.get("/projects", response_model=list[ProjectRead])
def list_projects(db: Session = Depends(get_db)) -> list[ProjectRead]:
    projects = db.execute(select(Project)).scalars().all()
    return [ProjectRead.model_validate(project) for project in projects]


@router.post("/projects", response_model=ProjectRead)
def create_project(payload: ProjectCreate, db: Session = Depends(get_db)) -> ProjectRead:
    project = Project(
        mission_id=payload.mission_id,
        title=payload.title,
        description=payload.description,
        repo_url=payload.repo_url,
        tags=payload.tags,
        created_at=now_utc(),
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return ProjectRead.model_validate(project)

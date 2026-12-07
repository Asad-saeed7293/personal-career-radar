from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.skill import ReviewReminder
from app.repositories.skill_repo import SkillRepo
from app.schemas.skill_schemas import ReminderRead, RoadmapResponse, SkillRead
from app.services.skill_service import SkillService
from app.utils.errors import ApiError

from app.api.deps_auth import require_current_user


router = APIRouter(dependencies=[Depends(require_current_user)])


@router.get("/skills", response_model=list[SkillRead])
def list_skills(db: Session = Depends(get_db)) -> list[SkillRead]:
    repo = SkillRepo(db)
    return [SkillRead.model_validate(skill) for skill in repo.list_all()]


@router.get("/skills/roadmap", response_model=RoadmapResponse)
def get_roadmap(db: Session = Depends(get_db)) -> RoadmapResponse:
    return SkillService(db).generate_roadmap()


@router.get("/reminders", response_model=list[ReminderRead])
def list_reminders(db: Session = Depends(get_db)) -> list[ReminderRead]:
    reminders = db.execute(select(ReviewReminder).where(ReviewReminder.is_done.is_(False))).scalars().all()
    return [ReminderRead.model_validate(reminder) for reminder in reminders]


@router.post("/reminders/{reminder_id}/done", response_model=ReminderRead)
def mark_reminder_done(reminder_id: int, db: Session = Depends(get_db)) -> ReminderRead:
    reminder = db.get(ReviewReminder, reminder_id)
    if reminder is None:
        raise ApiError(404, "not_found", "Reminder not found")
    reminder.is_done = True
    db.commit()
    return ReminderRead.model_validate(reminder)

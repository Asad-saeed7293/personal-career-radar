from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.discovery import Discovery
from app.models.mission import Mission
from app.models.skill import Skill
from app.utils.timezone import now_utc, to_karachi

router = APIRouter()


@router.get("/dashboard/metrics")
def dashboard_metrics(db: Session = Depends(get_db)) -> dict:
    total_discoveries = db.execute(select(func.count()).select_from(Discovery)).scalar_one()

    today_karachi = to_karachi(now_utc()).date()
    new_today = 0
    for (first_seen_at,) in db.execute(select(Discovery.first_seen_at)):
        if to_karachi(first_seen_at).date() == today_karachi:
            new_today += 1

    missions_by_status: dict[str, int] = {}
    for status, count in db.execute(select(Mission.status, func.count()).group_by(Mission.status)):
        missions_by_status[status] = count

    skills_by_level: dict[str, int] = {}
    for level, count in db.execute(select(Skill.level, func.count()).group_by(Skill.level)):
        skills_by_level[level] = count

    return {
        "total_discoveries": total_discoveries,
        "new_today": new_today,
        "missions_by_status": missions_by_status,
        "skills_by_level": skills_by_level,
    }

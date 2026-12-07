from datetime import datetime, time, timedelta, timezone
from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.discovery import Discovery
from app.models.mission import Mission
from app.models.skill import Skill
from app.utils.timezone import KARACHI_TZ, now_utc, to_karachi

from app.api.deps_auth import require_current_user


router = APIRouter(dependencies=[Depends(require_current_user)])


@router.get("/dashboard/metrics")
def dashboard_metrics(db: Session = Depends(get_db)) -> dict:
    total_discoveries = db.execute(select(func.count()).select_from(Discovery)).scalar_one()

    today_karachi = to_karachi(now_utc()).date()
    local_midnight = datetime.combine(today_karachi, time.min, tzinfo=KARACHI_TZ)
    start_utc = local_midnight.astimezone(timezone.utc)
    end_utc = (local_midnight + timedelta(days=1)).astimezone(timezone.utc)
    new_today = db.execute(
        select(func.count())
        .select_from(Discovery)
        .where(Discovery.first_seen_at >= start_utc, Discovery.first_seen_at < end_utc)
    ).scalar_one()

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

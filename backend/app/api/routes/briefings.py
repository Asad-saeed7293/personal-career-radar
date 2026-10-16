from datetime import date

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.briefing_schemas import BriefingRead
from app.services.briefing_service import BriefingService
from app.utils.errors import ApiError

router = APIRouter()


@router.get("/briefings/latest", response_model=BriefingRead)
def get_latest_briefing(db: Session = Depends(get_db)) -> BriefingRead:
    briefing = BriefingService(db).get_latest()
    if briefing is None:
        raise ApiError(404, "not_found", "No briefing has been generated yet")
    return BriefingRead.model_validate(briefing)


@router.get("/briefings/{briefing_date}", response_model=BriefingRead)
def get_briefing_by_date(briefing_date: date, db: Session = Depends(get_db)) -> BriefingRead:
    briefing = BriefingService(db).get_for_date(briefing_date)
    if briefing is None:
        raise ApiError(404, "not_found", "No briefing exists for that date")
    return BriefingRead.model_validate(briefing)


@router.post("/briefings/generate", response_model=BriefingRead)
async def generate_briefing(db: Session = Depends(get_db)) -> BriefingRead:
    briefing = await BriefingService(db).generate_for_today()
    return BriefingRead.model_validate(briefing)

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.mission import AcceptanceCriterion, Mission
from app.models.skill import ReviewReminder


class MissionRepo:
    def __init__(self, db: Session):
        self.db = db

    def add(self, mission: Mission) -> Mission:
        self.db.add(mission)
        return mission

    def get(self, mission_id: int) -> Mission | None:
        return self.db.execute(
            select(Mission).options(joinedload(Mission.acceptance_criteria), joinedload(Mission.discovery))
            .where(Mission.id == mission_id)
        ).unique().scalar_one_or_none()

    def list_all(self) -> list[Mission]:
        return list(
            self.db.execute(
                select(Mission)
                .options(joinedload(Mission.acceptance_criteria), joinedload(Mission.discovery))
                .order_by(Mission.deadline_at.asc(), Mission.priority.desc())
            ).unique().scalars().all()
        )

    def add_criterion(self, criterion: AcceptanceCriterion) -> AcceptanceCriterion:
        self.db.add(criterion)
        return criterion

    def get_criterion(self, criterion_id: int, mission_id: int) -> AcceptanceCriterion | None:
        return self.db.execute(
            select(AcceptanceCriterion)
            .join(Mission, Mission.id == AcceptanceCriterion.mission_id)
            .where(AcceptanceCriterion.id == criterion_id, Mission.id == mission_id)
        ).scalar_one_or_none()

    def add_reminder(self, reminder: ReviewReminder) -> ReviewReminder:
        self.db.add(reminder)
        return reminder

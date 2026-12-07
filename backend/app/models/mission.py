from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.auth import OwnedRecord
from app.models.discovery import Discovery


class Mission(OwnedRecord, Base):
    __tablename__ = "missions"

    id: Mapped[int] = mapped_column(primary_key=True)
    discovery_id: Mapped[int | None] = mapped_column(ForeignKey("discoveries.id"), nullable=True)
    title: Mapped[str] = mapped_column(String(256))
    objective: Mapped[str] = mapped_column(Text)
    use_case: Mapped[str] = mapped_column(Text)
    prerequisites: Mapped[str] = mapped_column(Text, default="")
    required_tools: Mapped[list] = mapped_column(JSON, default=list)
    plan_steps: Mapped[list] = mapped_column(JSON, default=list)
    code_deliverables: Mapped[str] = mapped_column(Text, default="")
    tests_and_acceptance: Mapped[str] = mapped_column(Text, default="")
    size: Mapped[str] = mapped_column(String(16))
    difficulty: Mapped[str] = mapped_column(String(16))
    estimated_hours: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(16), default="inbox")
    priority: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    deadline_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    scheduled_for: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    time_spent_minutes: Mapped[int] = mapped_column(Integer, default=0)
    completion_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    documentation_links: Mapped[list] = mapped_column(JSON, default=list)
    known_costs: Mapped[str | None] = mapped_column(String(512), nullable=True)
    portfolio_potential: Mapped[str | None] = mapped_column(Text, nullable=True)
    skill_tag: Mapped[str | None] = mapped_column(String(64), nullable=True)
    generation_provider: Mapped[str] = mapped_column(String(32), default="unknown")

    acceptance_criteria: Mapped[list["AcceptanceCriterion"]] = relationship(
        back_populates="mission", cascade="all, delete-orphan"
    )
    discovery: Mapped["Discovery | None"] = relationship()


class AcceptanceCriterion(Base):
    __tablename__ = "acceptance_criteria"

    id: Mapped[int] = mapped_column(primary_key=True)
    mission_id: Mapped[int] = mapped_column(ForeignKey("missions.id"))
    description: Mapped[str] = mapped_column(Text)
    is_met: Mapped[bool] = mapped_column(Boolean, default=False)

    mission: Mapped[Mission] = relationship(back_populates="acceptance_criteria")

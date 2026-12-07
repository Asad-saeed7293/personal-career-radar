from __future__ import annotations

from datetime import date as date_type
from datetime import datetime

from sqlalchemy import JSON, Boolean, Date, DateTime, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.models.auth import OwnedRecord


class Briefing(OwnedRecord, Base):
    __tablename__ = "briefings"
    __table_args__ = (UniqueConstraint("owner_id", "briefing_date", name="uq_briefings_owner_date"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    briefing_date: Mapped[date_type] = mapped_column(Date)
    generated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    headline_discovery_ids: Mapped[list] = mapped_column(JSON, default=list)
    model_releases: Mapped[list] = mapped_column(JSON, default=list)
    repos_to_explore: Mapped[list] = mapped_column(JSON, default=list)
    papers: Mapped[list] = mapped_column(JSON, default=list)
    recommended_resource: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    concept_to_study: Mapped[str] = mapped_column(String(512))
    mission_discovery_id: Mapped[int | None] = mapped_column(ForeignKey("discoveries.id"), nullable=True)
    low_priority_ids: Mapped[list] = mapped_column(JSON, default=list)
    llm_used: Mapped[bool] = mapped_column(Boolean, default=False)
    generation_provider: Mapped[str] = mapped_column(String(32), default="unknown")

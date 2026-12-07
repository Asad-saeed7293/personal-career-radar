from __future__ import annotations

from datetime import datetime

from sqlalchemy import JSON, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[int] = mapped_column(primary_key=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(128))
    kind: Mapped[str] = mapped_column(String(32))
    base_url: Mapped[str] = mapped_column(String(512))
    enabled: Mapped[bool] = mapped_column(default=True)


class SourceRun(Base):
    __tablename__ = "source_runs"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    finished_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(16))
    items_found: Mapped[int] = mapped_column(default=0)
    items_new: Mapped[int] = mapped_column(default=0)
    error_message: Mapped[str | None] = mapped_column(String(1024), nullable=True)

    source: Mapped[Source] = relationship()

    @property
    def source_slug(self) -> str | None:
        return self.source.slug if self.source is not None else None


class Discovery(Base):
    __tablename__ = "discoveries"

    id: Mapped[int] = mapped_column(primary_key=True)
    source_id: Mapped[int] = mapped_column(ForeignKey("sources.id"))
    external_id: Mapped[str | None] = mapped_column(String(256), nullable=True)
    title: Mapped[str] = mapped_column(String(512))
    url: Mapped[str] = mapped_column(String(1024), unique=True)
    content_hash: Mapped[str] = mapped_column(String(64), unique=True)
    category: Mapped[str] = mapped_column(String(32))
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    first_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    last_seen_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    summary: Mapped[str] = mapped_column(String(2048))
    relevance_score: Mapped[float] = mapped_column(Float)
    score_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    implementation_potential: Mapped[str] = mapped_column(String(16))
    raw_metadata: Mapped[dict] = mapped_column(JSON, default=dict)
    is_bookmarked: Mapped[bool] = mapped_column(default=False)
    is_read: Mapped[bool] = mapped_column(default=False)
    is_dismissed: Mapped[bool] = mapped_column(default=False)

    source: Mapped[Source] = relationship()
    personal_states: Mapped[list["UserDiscoveryState"]] = relationship(
        back_populates="discovery", cascade="all, delete-orphan"
    )

    @property
    def repository_language(self) -> str | None:
        value = self.raw_metadata.get("language")
        return value if isinstance(value, str) else None

    @property
    def repository_stars(self) -> int | None:
        value = self.raw_metadata.get("stargazers_count")
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    @property
    def repository_activity_at(self) -> datetime | None:
        value = self.raw_metadata.get("pushed_at")
        if not isinstance(value, str):
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    @property
    def repository_owner(self) -> str | None:
        value = self.raw_metadata.get("owner")
        return value if isinstance(value, str) else None

    @property
    def repository_forks(self) -> int | None:
        value = self.raw_metadata.get("forks_count")
        return value if isinstance(value, int) and not isinstance(value, bool) else None

    @property
    def repository_license(self) -> str | None:
        value = self.raw_metadata.get("license")
        return value if isinstance(value, str) else None

    @property
    def repository_topics(self) -> list[str]:
        value = self.raw_metadata.get("topics")
        return [item for item in value if isinstance(item, str)] if isinstance(value, list) else []

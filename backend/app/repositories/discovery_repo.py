from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.discovery import Discovery, Source
from app.models.discovery import SourceRun as SourceRunModel
from app.schemas.discovery_schemas import DiscoveryFilters


class DiscoveryRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create_source(self, slug: str, name: str, kind: str, base_url: str) -> Source:
        source = self.db.execute(select(Source).where(Source.slug == slug)).scalar_one_or_none()
        if source:
            return source
        source = Source(slug=slug, name=name, kind=kind, base_url=base_url, enabled=True)
        self.db.add(source)
        self.db.flush()
        return source

    def existing_hash_to_id_and_urls(self) -> tuple[dict[str, int], set[str]]:
        rows = self.db.execute(select(Discovery.content_hash, Discovery.id, Discovery.url)).all()
        hash_to_id = {row[0]: row[1] for row in rows}
        urls = {row[2] for row in rows}
        return hash_to_id, urls

    def add_discovery(self, discovery: Discovery) -> Discovery:
        self.db.add(discovery)
        self.db.flush()
        return discovery

    def touch_last_seen(self, discovery_id: int, when: datetime) -> None:
        discovery = self.db.get(Discovery, discovery_id)
        if discovery is not None:
            discovery.last_seen_at = when

    def record_source_run(
        self,
        source_id: int,
        started_at: datetime,
        finished_at: datetime,
        status: str,
        items_found: int,
        items_new: int,
        error_message: str | None,
    ) -> SourceRunModel:
        run = SourceRunModel(
            source_id=source_id,
            started_at=started_at,
            finished_at=finished_at,
            status=status,
            items_found=items_found,
            items_new=items_new,
            error_message=error_message,
        )
        self.db.add(run)
        return run

    def list(self, filters: DiscoveryFilters, page: int, page_size: int) -> tuple[list[Discovery], int]:
        query = select(Discovery)
        count_query = select(func.count()).select_from(Discovery)

        if filters.category:
            query = query.where(Discovery.category == filters.category)
            count_query = count_query.where(Discovery.category == filters.category)
        if filters.source_slug:
            query = query.join(Source, Discovery.source_id == Source.id).where(Source.slug == filters.source_slug)
            count_query = count_query.join(Source, Discovery.source_id == Source.id).where(
                Source.slug == filters.source_slug
            )
        if filters.min_score is not None:
            query = query.where(Discovery.relevance_score >= filters.min_score)
            count_query = count_query.where(Discovery.relevance_score >= filters.min_score)
        if filters.search:
            like = f"%{filters.search.lower()}%"
            query = query.where(func.lower(Discovery.title).like(like))
            count_query = count_query.where(func.lower(Discovery.title).like(like))

        if filters.sort == "date":
            query = query.order_by(Discovery.published_at.desc().nullslast())
        else:
            query = query.order_by(Discovery.relevance_score.desc())

        total = self.db.execute(count_query).scalar_one()
        items = list(self.db.execute(query.offset((page - 1) * page_size).limit(page_size)).scalars().all())
        return items, total

    def get(self, discovery_id: int) -> Discovery | None:
        return self.db.get(Discovery, discovery_id)

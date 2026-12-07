from datetime import datetime

from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.models.auth import UserDiscoveryState
from app.models.discovery import Discovery, Source
from app.models.discovery import SourceRun as SourceRunModel
from app.schemas.discovery_schemas import DiscoveryFilters
from app.services.career_profile import career_score_expression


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

    def list(
        self,
        filters: DiscoveryFilters,
        page: int,
        page_size: int,
        career_interests: list[dict] | None = None,
    ) -> tuple[list[Discovery], int]:
        query = select(Discovery).options(joinedload(Discovery.source))
        count_query = select(func.count()).select_from(Discovery)
        user_id = self.db.info.get("user_id")
        if user_id is not None:
            state_join = and_(
                UserDiscoveryState.discovery_id == Discovery.id,
                UserDiscoveryState.user_id == user_id,
            )
            query = query.outerjoin(UserDiscoveryState, state_join).options(
                selectinload(Discovery.personal_states)
            )
            count_query = count_query.outerjoin(UserDiscoveryState, state_join)

        if filters.category:
            categories = {
                "github_resources": ("github_repo", "github_release"),
                "content_resources": ("engineering_blog", "podcast_episode", "research_paper"),
            }.get(filters.category)
            category_filter = (
                Discovery.category.in_(categories) if categories else Discovery.category == filters.category
            )
            query = query.where(category_filter)
            count_query = count_query.where(category_filter)
        if filters.source_slug:
            query = query.join(Source, Discovery.source_id == Source.id).where(Source.slug == filters.source_slug)
            count_query = count_query.join(Source, Discovery.source_id == Source.id).where(
                Source.slug == filters.source_slug
            )
        if filters.domain:
            terms = (
                ("power bi", "powerbi", "dax", "fabric", "sql", "analytics", "data", "business intelligence", "dashboard", "warehouse", "dbt")
                if filters.domain == "bi"
                else ("ai", "llm", "agent", "mcp", "rag", "ollama", "qwen", "automation", "model")
            )
            text = func.lower(Discovery.title + " " + Discovery.summary + " " + Discovery.category)
            domain_filter = or_(*(text.like(f"%{term}%") for term in terms))
            query = query.where(domain_filter)
            count_query = count_query.where(domain_filter)
        if filters.min_score is not None:
            query = query.where(Discovery.relevance_score >= filters.min_score)
            count_query = count_query.where(Discovery.relevance_score >= filters.min_score)
        if filters.search:
            like = f"%{filters.search.lower()}%"
            search_filter = func.lower(Discovery.title).like(like) | func.lower(Discovery.summary).like(like)
            query = query.where(search_filter)
            count_query = count_query.where(search_filter)
        if filters.bookmarked_only:
            if user_id is None:
                personal_filter = Discovery.is_bookmarked.is_(True)
            else:
                personal_filter = UserDiscoveryState.is_bookmarked.is_(True)
            query = query.where(personal_filter)
            count_query = count_query.where(personal_filter)
        if filters.unread_only:
            if user_id is None:
                personal_filter = Discovery.is_read.is_(False)
            else:
                personal_filter = or_(UserDiscoveryState.is_read.is_(False), UserDiscoveryState.id.is_(None))
            query = query.where(personal_filter)
            count_query = count_query.where(personal_filter)
        if not filters.include_dismissed:
            if user_id is None:
                personal_filter = Discovery.is_dismissed.is_(False)
            else:
                personal_filter = or_(UserDiscoveryState.is_dismissed.is_(False), UserDiscoveryState.id.is_(None))
            query = query.where(personal_filter)
            count_query = count_query.where(personal_filter)

        if filters.sort == "career" and career_interests:
            query = query.order_by(career_score_expression(career_interests).desc(), Discovery.published_at.desc().nullslast())
        elif filters.sort == "date":
            query = query.order_by(Discovery.published_at.desc().nullslast())
        elif filters.sort == "oldest":
            query = query.order_by(Discovery.published_at.asc().nullsfirst())
        else:
            query = query.order_by(Discovery.relevance_score.desc())

        total = self.db.execute(count_query).scalar_one()
        items = list(self.db.execute(query.offset((page - 1) * page_size).limit(page_size)).scalars().all())
        return items, total

    def get(self, discovery_id: int) -> Discovery | None:
        return self.db.execute(
            select(Discovery).options(
                joinedload(Discovery.source),
                selectinload(Discovery.personal_states),
            ).where(Discovery.id == discovery_id)
        ).scalar_one_or_none()

import pytest

from app.models.discovery import Discovery, Source
from app.services.briefing_service import BriefingService
from app.services.llm.base import LLMProviderError
from app.utils.timezone import now_utc


def _add_discovery(db_session, title: str, category: str, score: float) -> Discovery:
    source = db_session.query(Source).filter_by(slug="github").one_or_none()
    if source is None:
        source = Source(slug="github", name="GitHub", kind="code", base_url="https://github.com", enabled=True)
        db_session.add(source)
        db_session.flush()
    now = now_utc()
    discovery = Discovery(
        source_id=source.id,
        title=title,
        url=f"https://example.com/{title.replace(' ', '-').lower()}",
        content_hash=f"hash-{title}",
        category=category,
        published_at=now,
        first_seen_at=now,
        last_seen_at=now,
        summary="summary",
        relevance_score=score,
        score_breakdown={},
        implementation_potential="medium",
    )
    db_session.add(discovery)
    db_session.commit()
    return discovery


class FailingProvider:
    name = "openai"

    def is_configured(self) -> bool:
        return True

    async def generate_briefing(self, discoveries):
        raise LLMProviderError("boom")

    async def generate_mission(self, discovery, context):
        raise LLMProviderError("boom")

    async def generate_recap(self, mission):
        raise LLMProviderError("boom")


@pytest.mark.asyncio
async def test_generate_is_idempotent_for_same_karachi_date(db_session):
    _add_discovery(db_session, "Repo One", "github_repo", 80)
    service = BriefingService(db_session)

    first = await service.generate_for_today()
    second = await service.generate_for_today()

    assert first.id == second.id
    from app.models.briefing import Briefing

    assert db_session.query(Briefing).count() == 1


@pytest.mark.asyncio
async def test_explicit_regeneration_refreshes_same_briefing_from_new_sources(db_session):
    first_discovery = _add_discovery(db_session, "First Repo", "github_repo", 80)
    service = BriefingService(db_session)
    first = await service.generate_for_today()

    new_discovery = _add_discovery(db_session, "More Relevant SQL RAG Repo", "github_repo", 99)
    regenerated = await service.generate_for_today(force=True)

    assert regenerated.id == first.id
    assert regenerated.headline_discovery_ids == [new_discovery.id]
    assert first_discovery.id not in regenerated.headline_discovery_ids


@pytest.mark.asyncio
async def test_few_discoveries_yields_shorter_not_fabricated_briefing(db_session):
    _add_discovery(db_session, "Solo Repo", "github_repo", 50)
    service = BriefingService(db_session)

    briefing = await service.generate_for_today()

    mentioned = set(briefing.repos_to_explore) | set(briefing.model_releases) | set(briefing.papers)
    assert mentioned <= {"Solo Repo"}


@pytest.mark.asyncio
async def test_llm_used_is_false_when_resolved_provider_is_null(db_session):
    from app.services.llm.null_provider import NullProvider

    _add_discovery(db_session, "Repo One", "github_repo", 80)
    service = BriefingService(db_session, provider=NullProvider())

    briefing = await service.generate_for_today()

    assert briefing.llm_used is False
    assert briefing.generation_provider == "template"


@pytest.mark.asyncio
async def test_generate_uses_null_provider_fallback_when_llm_fails(db_session):
    _add_discovery(db_session, "Repo One", "github_repo", 80)
    _add_discovery(db_session, "Repo Two", "github_repo", 70)
    service = BriefingService(db_session, provider=FailingProvider())

    briefing = await service.generate_for_today()

    assert briefing.llm_used is False
    assert briefing.concept_to_study

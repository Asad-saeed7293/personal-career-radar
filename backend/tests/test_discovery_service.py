from datetime import datetime, timedelta, timezone

import pytest

from app.models.discovery import Discovery, Source
from app.models.mission import Mission
from app.services.collectors.base import CollectorError, RawDiscovery
from app.services.discovery_service import run_discovery_refresh
from app.utils.timezone import now_utc


class FakeCollector:
    def __init__(self, slug: str, items: list[RawDiscovery] | None = None, error: CollectorError | None = None):
        self.slug = slug
        self._items = items or []
        self._error = error

    async def collect(self, client):
        if self._error:
            raise self._error
        return self._items


def _raw(title: str, url: str, source_slug: str = "github", category: str = "github_repo") -> RawDiscovery:
    return RawDiscovery(
        title=title,
        url=url,
        source_slug=source_slug,
        category=category,
        published_at=datetime.now(timezone.utc),
        summary="",
        metrics={"stars": 10},
    )


@pytest.mark.asyncio
async def test_refresh_persists_new_and_skips_duplicates(db_session):
    item = _raw("Cool Repo", "https://example.com/repo")
    collector = FakeCollector("github", items=[item])

    first_summary = await run_discovery_refresh(db_session, collectors=[collector])
    assert first_summary.total_new == 1
    assert db_session.query(Discovery).count() == 1

    second_summary = await run_discovery_refresh(db_session, collectors=[collector])
    assert second_summary.total_new == 0
    assert db_session.query(Discovery).count() == 1


@pytest.mark.asyncio
async def test_one_collector_failure_does_not_abort_others(db_session):
    failing = FakeCollector("arxiv", error=CollectorError("arxiv", "timed out"))
    working = FakeCollector("github", items=[_raw("Working Repo", "https://example.com/working")])

    summary = await run_discovery_refresh(db_session, collectors=[failing, working])

    assert summary.total_new == 1
    assert db_session.query(Discovery).filter_by(url="https://example.com/working").count() == 1

    failed_source = db_session.query(Source).filter_by(slug="arxiv").one()
    from app.models.discovery import SourceRun

    failed_run = db_session.query(SourceRun).filter_by(source_id=failed_source.id).one()
    assert failed_run.status == "failed"
    assert failed_run.error_message == "timed out"


@pytest.mark.asyncio
async def test_second_refresh_does_not_duplicate_or_touch_first_seen_at(db_session):
    item = _raw("Cool Repo", "https://example.com/repo")
    collector = FakeCollector("github", items=[item])

    await run_discovery_refresh(db_session, collectors=[collector])
    original = db_session.query(Discovery).filter_by(url="https://example.com/repo").one()
    original_first_seen = original.first_seen_at

    await run_discovery_refresh(db_session, collectors=[collector])

    assert db_session.query(Discovery).count() == 1
    refreshed = db_session.query(Discovery).filter_by(url="https://example.com/repo").one()
    assert refreshed.first_seen_at == original_first_seen


@pytest.mark.asyncio
async def test_refresh_never_touches_existing_missions(db_session):
    mission = Mission(
        title="Existing Mission",
        objective="objective",
        use_case="use case",
        size="normal",
        difficulty="medium",
        estimated_hours=3.0,
        status="in_progress",
        created_at=now_utc(),
        deadline_at=now_utc() + timedelta(hours=24),
    )
    db_session.add(mission)
    db_session.commit()
    mission_id = mission.id

    collector = FakeCollector("github", items=[_raw("New Repo", "https://example.com/new")])
    await run_discovery_refresh(db_session, collectors=[collector])

    reloaded = db_session.query(Mission).filter_by(id=mission_id).one()
    assert reloaded.title == "Existing Mission"
    assert reloaded.status == "in_progress"

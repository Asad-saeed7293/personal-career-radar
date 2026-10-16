import pytest

from app.models.discovery import Discovery, Source
from app.models.mission import Mission
from app.models.skill import ReviewReminder
from app.services.discovery_service import run_discovery_refresh
from app.services.mission_service import InvalidStatusError, MissionService
from app.utils.timezone import compute_deadline, now_utc, to_karachi


def _seed_discovery(db_session) -> Discovery:
    source = Source(slug="github", name="GitHub", kind="code", base_url="https://github.com", enabled=True)
    db_session.add(source)
    db_session.flush()
    now = now_utc()
    discovery = Discovery(
        source_id=source.id,
        title="Cool RAG Repo",
        url="https://example.com/rag-repo",
        content_hash="hash-1",
        category="github_repo",
        published_at=now,
        first_seen_at=now,
        last_seen_at=now,
        summary="A RAG repo",
        relevance_score=80.0,
        score_breakdown={},
        implementation_potential="high",
    )
    db_session.add(discovery)
    db_session.commit()
    return discovery


@pytest.mark.asyncio
async def test_deadline_is_24h_from_creation_utc_and_karachi_display(db_session):
    discovery = _seed_discovery(db_session)
    service = MissionService(db_session)
    mission = await service.create_from_discovery(discovery.id)

    assert mission.deadline_at == compute_deadline(mission.created_at)
    karachi_deadline = to_karachi(mission.deadline_at)
    assert karachi_deadline.utcoffset().total_seconds() == 5 * 3600


@pytest.mark.asyncio
async def test_create_from_discovery_populates_acceptance_criteria(db_session):
    discovery = _seed_discovery(db_session)
    service = MissionService(db_session)
    mission = await service.create_from_discovery(discovery.id)

    assert len(mission.acceptance_criteria) > 0


@pytest.mark.asyncio
async def test_invalid_status_transition_rejected(db_session):
    discovery = _seed_discovery(db_session)
    service = MissionService(db_session)
    mission = await service.create_from_discovery(discovery.id)

    with pytest.raises(InvalidStatusError):
        await service.update_status(mission.id, "not_a_real_status")


@pytest.mark.asyncio
async def test_completing_mission_creates_review_reminders_and_recap(db_session):
    discovery = _seed_discovery(db_session)
    service = MissionService(db_session)
    mission = await service.create_from_discovery(discovery.id)

    completed = await service.update_status(mission.id, "completed", completion_notes="Done it")

    assert completed.status == "completed"
    assert "Recap" in completed.completion_notes

    reminders = db_session.query(ReviewReminder).filter_by(mission_id=mission.id).all()
    assert len(reminders) == 3


@pytest.mark.asyncio
async def test_refresh_does_not_mutate_existing_mission_rows(db_session):
    discovery = _seed_discovery(db_session)
    service = MissionService(db_session)
    mission = await service.create_from_discovery(discovery.id)
    mission_id = mission.id
    original_title = mission.title

    class EmptyCollector:
        slug = "github"

        async def collect(self, client):
            return []

    await run_discovery_refresh(db_session, collectors=[EmptyCollector()])

    reloaded = db_session.query(Mission).filter_by(id=mission_id).one()
    assert reloaded.title == original_title

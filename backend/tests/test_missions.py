from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.models.discovery import Discovery, Source
from app.models.mission import Mission
from app.models.skill import ReviewReminder
from app.schemas.mission_schemas import StatusUpdateRequest
from app.services.discovery_service import run_discovery_refresh
from app.services.mission_service import InvalidStatusError, MissionService
from app.utils.timezone import compute_deadline, now_utc, to_karachi
from tests.conftest import override_test_admin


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


def test_completion_request_requires_user_evidence():
    with pytest.raises(ValueError, match="Completion evidence is required"):
        StatusUpdateRequest(status="completed")

    request = StatusUpdateRequest(status="completed", completion_notes="Built and tested the deliverable.")
    assert request.completion_notes == "Built and tested the deliverable."


def test_learning_task_stays_linked_to_source_and_editable_after_creation(db_session):
    discovery = _seed_discovery(db_session)
    app = create_app()
    override_test_admin(app, db_session)
    client = TestClient(app)

    created = client.post(
        "/api/missions",
        json={
            "discovery_id": discovery.id,
            "source_url": discovery.url,
            "title": "Practice the linked RAG technique",
            "objective": "Build a small RAG example",
            "outcome": "Build a documented RAG example over sample BI documentation",
            "use_case": "Evaluate it against a BI reporting question",
            "estimated_minutes": 45,
            "estimated_hours": 0.75,
            "deadline_at": (now_utc() + timedelta(hours=12)).isoformat(),
            "prerequisites": "Use a non-sensitive sample dataset",
            "plan_steps": ["Read source", "Build example"],
            "acceptance_criteria": ["Example runs", "Evidence recorded"],
            "priority": 4,
        },
    )

    assert created.status_code == 200, created.text
    task = created.json()
    assert task["discovery_id"] == discovery.id
    assert task["documentation_links"][0] == discovery.url
    assert task["discovery"]["title"] == discovery.title

    updated = client.patch(
        f"/api/missions/{task['id']}",
        json={
            "title": "Updated practical task",
            "priority": 5,
            "estimated_hours": 1.25,
            "plan_steps": ["Read source", "Build and test"],
            "completion_notes": "Saved intermediate experiment notes.",
        },
    )
    assert updated.status_code == 200, updated.text
    persisted = client.get(f"/api/missions/{task['id']}").json()
    assert persisted["title"] == "Updated practical task"
    assert persisted["priority"] == 5
    assert persisted["plan_steps"][-1] == "Build and test"
    assert persisted["completion_notes"] == "Saved intermediate experiment notes."
    assert persisted["discovery"]["url"] == discovery.url


@pytest.mark.asyncio
async def test_deadline_is_24h_from_creation_utc_and_karachi_display(db_session):
    discovery = _seed_discovery(db_session)
    service = MissionService(db_session)
    mission = await service.create_from_discovery(discovery.id)
    assert mission.generation_provider == "template"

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
async def test_completing_mission_creates_portfolio_project_record(db_session):
    discovery = _seed_discovery(db_session)
    service = MissionService(db_session)
    mission = await service.create_from_discovery(discovery.id)

    await service.update_status(mission.id, "completed", completion_notes="Done it")

    from app.models.project import Project

    projects = db_session.query(Project).filter_by(mission_id=mission.id).all()
    assert len(projects) == 1
    assert projects[0].title == mission.title


@pytest.mark.asyncio
async def test_repeated_completion_does_not_duplicate_skill_or_portfolio_records(db_session):
    from app.models.project import Project
    from app.models.skill import SkillAssessment

    discovery = _seed_discovery(db_session)
    service = MissionService(db_session)
    mission = await service.create_from_discovery(discovery.id)
    await service.update_status(mission.id, "completed", completion_notes="Evidence submitted")
    await service.update_status(mission.id, "completed", completion_notes="Evidence submitted again")

    assert db_session.query(SkillAssessment).filter_by(mission_id=mission.id).count() == 1
    assert db_session.query(Project).filter_by(mission_id=mission.id).count() == 1
    assert db_session.query(ReviewReminder).filter_by(mission_id=mission.id).count() == 3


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

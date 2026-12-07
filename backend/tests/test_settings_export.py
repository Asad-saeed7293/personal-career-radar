from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.models.discovery import Discovery, Source
from app.models.mission import Mission
from app.utils.timezone import now_utc
from tests.conftest import override_test_admin


def _build_client(db_session):
    app = create_app()
    override_test_admin(app, db_session)
    return TestClient(app)


def test_settings_endpoint_never_returns_raw_api_key_value(db_session):
    client = _build_client(db_session)
    response = client.get("/api/settings")
    assert response.status_code == 200
    body = response.json()
    assert "openai_api_key" not in body
    assert "sk-" not in str(body)
    assert "api_key" not in body


def test_ai_provider_health_endpoint_reports_template_fallback(db_session):
    client = _build_client(db_session)
    response = client.post("/api/settings/ai/health")

    assert response.status_code == 200
    assert response.json()["provider"] == "template"
    assert response.json()["healthy"] is True
    assert "no external AI service" in response.json()["message"]


def test_settings_update_persists_schedule_override(db_session):
    client = _build_client(db_session)
    response = client.put("/api/settings", json={"scheduler_hour": 10, "scheduler_minute": 15})
    assert response.status_code == 200
    body = response.json()
    assert body["scheduler_hour"] == 10
    assert body["scheduler_minute"] == 15

    refreshed = client.get("/api/settings").json()
    assert refreshed["scheduler_hour"] == 10
    assert refreshed["scheduler_minute"] == 15
    assert len(refreshed["available_source_slugs"]) == 12


def test_career_profile_interests_and_daily_budget_persist(db_session):
    client = _build_client(db_session)
    updated = client.put(
        "/api/settings",
        json={
            "career_interests": [
                {"name": "Power BI", "level": "competent", "priority": 5},
                {"name": "dbt", "level": "beginner", "priority": 3},
            ],
            "daily_time_budget_minutes": 60,
        },
    )

    assert updated.status_code == 200
    settings = updated.json()
    assert settings["daily_time_budget_minutes"] == 60
    assert settings["career_interests"] == [
        {"name": "Power BI", "level": "competent", "priority": 5},
        {"name": "dbt", "level": "beginner", "priority": 3},
    ]
    assert client.get("/api/settings").json()["career_interests"] == settings["career_interests"]


def test_career_profile_rejects_duplicate_interests(db_session):
    response = _build_client(db_session).put(
        "/api/settings",
        json={
            "career_interests": [
                {"name": "SQL", "priority": 4},
                {"name": " sql ", "priority": 2},
            ]
        },
    )

    assert response.status_code == 422


def test_export_returns_real_persisted_data_only(db_session):
    source = Source(slug="github", name="GitHub", kind="code", base_url="https://github.com", enabled=True)
    db_session.add(source)
    db_session.flush()
    now = datetime.now(timezone.utc)
    discovery = Discovery(
        source_id=source.id,
        title="Repo One",
        url="https://example.com/repo-one",
        content_hash="hash-repo-one",
        category="github_repo",
        published_at=now,
        first_seen_at=now,
        last_seen_at=now,
        summary="summary",
        relevance_score=80.0,
        score_breakdown={},
        implementation_potential="high",
    )
    db_session.add(discovery)
    mission = Mission(
        title="Existing Mission",
        objective="objective",
        use_case="use case",
        size="normal",
        difficulty="medium",
        estimated_hours=3.0,
        status="inbox",
        created_at=now_utc(),
        deadline_at=now_utc(),
    )
    db_session.add(mission)
    db_session.commit()

    client = _build_client(db_session)
    response = client.get("/api/export")
    assert response.status_code == 200
    body = response.json()

    assert len(body["discoveries"]) == 1
    assert body["discoveries"][0]["title"] == "Repo One"
    assert len(body["missions"]) == 1
    assert body["missions"][0]["title"] == "Existing Mission"
    assert body["skills"] == []
    assert body["projects"] == []

from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.main import create_app
from app.models.auth import User
from app.models.discovery import Discovery, Source
from app.models.settings import AppSetting
from app.services.collectors.base import RawDiscovery
from app.utils.timezone import now_utc
from tests.conftest import override_test_admin


def _build_client(db_session):
    app = create_app()
    override_test_admin(app, db_session)
    return TestClient(app)


def _seed_discovery(db_session, title: str, category: str, score: float) -> Discovery:
    source = db_session.query(Source).filter_by(slug="github").one_or_none()
    if source is None:
        source = Source(slug="github", name="GitHub", kind="code", base_url="https://github.com", enabled=True)
        db_session.add(source)
        db_session.flush()
    now = datetime.now(timezone.utc)
    discovery = Discovery(
        source_id=source.id,
        external_id=None,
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
        raw_metadata={},
    )
    db_session.add(discovery)
    db_session.commit()
    return discovery


def test_list_filters_by_category_and_paginates(db_session):
    _seed_discovery(db_session, "Repo One", "github_repo", 80)
    _seed_discovery(db_session, "Paper One", "research_paper", 70)
    client = _build_client(db_session)

    response = client.get("/api/discoveries", params={"category": "github_repo", "page": 1, "page_size": 10})
    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["category"] == "github_repo"


def test_discovery_list_shows_career_relevance_and_domain_filter(db_session):
    _seed_discovery(db_session, "Power BI DAX semantic model update", "engineering_blog", 50)
    _seed_discovery(db_session, "Unrelated gardening article", "engineering_blog", 99)
    client = _build_client(db_session)

    response = client.get("/api/discoveries", params={"domain": "bi", "sort": "career"})

    assert response.status_code == 200
    body = response.json()
    assert body["total"] == 1
    item = body["items"][0]
    assert item["career_relevance_score"] > 0
    assert "Power BI" in item["career_relevance_reason"]
    assert item["recommended_action"] == "Read"


def test_refresh_endpoint_returns_summary(db_session):
    from app.api.routes import discoveries as discoveries_route

    class FakeCollector:
        slug = "github"

        async def collect(self, client):
            return [RawDiscovery(title="Fresh Repo", url="https://example.com/fresh", source_slug="github", category="github_repo")]

    app = create_app()
    override_test_admin(app, db_session)
    app.dependency_overrides[discoveries_route.get_collectors] = lambda: [FakeCollector()]
    client = TestClient(app)

    response = client.post("/api/discoveries/refresh")
    assert response.status_code == 200
    body = response.json()
    assert body["total_new"] == 1
    assert body["runs"][0]["source_slug"] == "github"


def test_dashboard_metrics_are_real_db_counts(db_session):
    _seed_discovery(db_session, "Repo One", "github_repo", 80)
    client = _build_client(db_session)

    response = client.get("/api/dashboard/metrics")
    assert response.status_code == 200
    body = response.json()
    assert body["total_discoveries"] == 1
    assert body["missions_by_status"] == {}
    assert body["skills_by_level"] == {}


def test_bookmark_and_read_state_persist_and_filter(db_session):
    discovery = _seed_discovery(db_session, "Saved repo", "github_repo", 80)
    client = _build_client(db_session)

    response = client.patch(
        f"/api/discoveries/{discovery.id}/state",
        json={"is_bookmarked": True, "is_read": True},
    )

    assert response.status_code == 200
    assert response.json()["is_bookmarked"] is True
    assert response.json()["is_read"] is True
    saved = client.get("/api/discoveries", params={"bookmarked_only": "true", "unread_only": "false"})
    assert saved.status_code == 200
    assert [item["id"] for item in saved.json()["items"]] == [discovery.id]
    unread = client.get("/api/discoveries", params={"unread_only": "true"})
    assert unread.json()["total"] == 0


def test_discovery_bookmarks_are_isolated_between_accounts(db_session):
    discovery = _seed_discovery(db_session, "Shared source, private state", "github_repo", 80)
    second_user = User(
        email="discovery-user@example.com",
        display_name="Discovery User",
        role="user",
        password_hash=None,
        is_active=True,
        setup_pending=False,
        created_at=now_utc(),
    )
    db_session.add(second_user)
    db_session.commit()

    app = create_app()
    override_test_admin(app, db_session)
    admin_client = TestClient(app)
    bookmarked = admin_client.patch(
        f"/api/discoveries/{discovery.id}/state",
        json={"is_bookmarked": True, "is_read": True},
    )
    assert bookmarked.status_code == 200
    assert bookmarked.json()["is_bookmarked"] is True

    override_test_admin(app, db_session, user_id=second_user.id)
    user_client = TestClient(app)
    shared = user_client.get(f"/api/discoveries/{discovery.id}")
    assert shared.status_code == 200
    assert shared.json()["is_bookmarked"] is False
    assert shared.json()["is_read"] is False
    assert user_client.get("/api/discoveries", params={"bookmarked_only": "true"}).json()["total"] == 0


def test_discovery_state_rejects_empty_patch(db_session):
    discovery = _seed_discovery(db_session, "Saved repo", "github_repo", 80)
    client = _build_client(db_session)

    response = client.patch(f"/api/discoveries/{discovery.id}/state", json={})

    assert response.status_code == 422


def test_discovery_can_be_dismissed_and_restored_without_deleting_it(db_session):
    discovery = _seed_discovery(db_session, "Dismiss this update", "engineering_blog", 55)
    client = _build_client(db_session)

    dismissed = client.patch(f"/api/discoveries/{discovery.id}/state", json={"is_dismissed": True})
    assert dismissed.status_code == 200
    assert dismissed.json()["is_dismissed"] is True
    assert client.get("/api/discoveries").json()["total"] == 0
    assert client.get("/api/discoveries", params={"include_dismissed": True}).json()["total"] == 1

    restored = client.patch(f"/api/discoveries/{discovery.id}/state", json={"is_dismissed": False})
    assert restored.status_code == 200
    assert client.get("/api/discoveries").json()["total"] == 1


def test_refresh_only_runs_sources_enabled_in_settings(db_session):
    from app.api.routes import discoveries as discoveries_route

    db_session.add(AppSetting(key="enabled_sources", value=["github"], updated_at=now_utc()))
    db_session.commit()

    class FakeCollector:
        def __init__(self, slug: str):
            self.slug = slug

        async def collect(self, client):
            return []

    app = create_app()
    override_test_admin(app, db_session)
    app.dependency_overrides[discoveries_route.get_collectors] = lambda: [
        FakeCollector("github"),
        FakeCollector("arxiv"),
    ]
    response = TestClient(app).post("/api/discoveries/refresh")

    assert response.status_code == 200
    assert [run["source_slug"] for run in response.json()["runs"]] == ["github"]

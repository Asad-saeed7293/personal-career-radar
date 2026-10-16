from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import create_app
from app.models.discovery import Discovery, Source
from app.services.collectors.base import RawDiscovery


def _build_client(db_session):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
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


def test_refresh_endpoint_returns_summary(db_session):
    from app.api.routes import discoveries as discoveries_route

    class FakeCollector:
        slug = "github"

        async def collect(self, client):
            return [RawDiscovery(title="Fresh Repo", url="https://example.com/fresh", source_slug="github", category="github_repo")]

    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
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

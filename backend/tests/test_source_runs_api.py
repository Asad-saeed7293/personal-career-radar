from datetime import datetime, timezone

from fastapi.testclient import TestClient

from app.database import get_db
from app.main import create_app
from app.models.discovery import Source, SourceRun


def _build_client(db_session):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)


def test_source_runs_endpoint_returns_real_persisted_runs(db_session):
    source = Source(slug="github", name="GitHub", kind="code", base_url="https://github.com", enabled=True)
    db_session.add(source)
    db_session.flush()
    now = datetime.now(timezone.utc)
    run = SourceRun(
        source_id=source.id,
        started_at=now,
        finished_at=now,
        status="success",
        items_found=3,
        items_new=2,
        error_message=None,
    )
    db_session.add(run)
    db_session.commit()

    client = _build_client(db_session)
    response = client.get("/api/source-runs")
    assert response.status_code == 200
    body = response.json()
    assert len(body) == 1
    assert body[0]["status"] == "success"
    assert body[0]["items_new"] == 2

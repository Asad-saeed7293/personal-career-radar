from datetime import datetime, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from app.models.discovery import Discovery, Source


def _make_source(db_session):
    source = Source(slug="github", name="GitHub", kind="github_repo", base_url="https://github.com", enabled=True)
    db_session.add(source)
    db_session.commit()
    return source


def test_discovery_url_unique_constraint(db_session):
    source = _make_source(db_session)
    now = datetime.now(timezone.utc)

    first = Discovery(
        source_id=source.id,
        external_id="1",
        title="First",
        url="https://example.com/a",
        content_hash="hash-a",
        category="github_repo",
        published_at=None,
        first_seen_at=now,
        last_seen_at=now,
        summary="summary",
        relevance_score=50.0,
        score_breakdown={},
        implementation_potential="medium",
        raw_metadata={},
    )
    db_session.add(first)
    db_session.commit()

    duplicate = Discovery(
        source_id=source.id,
        external_id="2",
        title="Second",
        url="https://example.com/a",
        content_hash="hash-b",
        category="github_repo",
        published_at=None,
        first_seen_at=now,
        last_seen_at=now,
        summary="summary 2",
        relevance_score=50.0,
        score_breakdown={},
        implementation_potential="medium",
        raw_metadata={},
    )
    db_session.add(duplicate)

    with pytest.raises(IntegrityError):
        db_session.commit()

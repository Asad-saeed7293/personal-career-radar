from datetime import datetime, timedelta, timezone

from app.services.scoring import ScoringInput, score_discovery


def _input(**overrides):
    base = dict(
        title="A Repo",
        summary="",
        category="github_repo",
        source_slug="github",
        published_at=None,
        metrics={},
    )
    base.update(overrides)
    return ScoringInput(**base)


def test_bi_and_ai_dense_github_repo_scores_high_across_buckets():
    item = _input(
        title="Text-to-SQL Agent for BigQuery with RAG and Prompt Tooling",
        summary="A tutorial repo showing an agent that uses embeddings and tool calling to query a data warehouse via SQL.",
        category="github_repo",
        source_slug="github",
        published_at=datetime.now(timezone.utc),
        metrics={"stars": 600},
    )
    result = score_discovery(item)
    assert result.breakdown["bi_relevance"] == 25
    assert result.breakdown["ai_engineering_value"] == 25
    assert result.breakdown["implementation_potential"] == 15
    assert result.breakdown["recency"] == 15
    assert result.breakdown["source_reliability"] == 10
    assert result.breakdown["adoption"] == 10
    assert result.total == 100
    assert result.potential_label == "high"


def test_missing_published_at_gets_recency_5():
    item = _input(published_at=None)
    result = score_discovery(item)
    assert result.breakdown["recency"] == 5


def test_unknown_source_gets_default_reliability_4():
    item = _input(source_slug="some_random_blog")
    result = score_discovery(item)
    assert result.breakdown["source_reliability"] == 4


def test_adoption_tier_boundaries():
    assert score_discovery(_input(metrics={"stars": 499})).breakdown["adoption"] == 6
    assert score_discovery(_input(metrics={"stars": 500})).breakdown["adoption"] == 10
    assert score_discovery(_input(metrics={"stars": 99})).breakdown["adoption"] == 3
    assert score_discovery(_input(metrics={"stars": 100})).breakdown["adoption"] == 6
    assert score_discovery(_input(metrics={"stars": 9})).breakdown["adoption"] == 1
    assert score_discovery(_input(metrics={"stars": 10})).breakdown["adoption"] == 3
    assert score_discovery(_input(metrics={})).breakdown["adoption"] == 0

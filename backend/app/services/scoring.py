from dataclasses import dataclass, field
from datetime import datetime

from app.utils.timezone import now_utc

_BI_KEYWORDS = {
    "sql",
    "bigquery",
    "power bi",
    "etl",
    "data model",
    "text-to-sql",
    "analytics",
    "dashboard",
    "data warehouse",
}

_AI_ENGINEERING_KEYWORDS = {
    "agent",
    "rag",
    "embedding",
    "vector",
    "fine-tun",
    "prompt",
    "llm",
    "mcp",
    "tool calling",
    "evaluation",
    "llmops",
}

_TUTORIAL_KEYWORDS = {"tutorial", "how to", "walkthrough", "notebook", "code"}
_LINKED_CODE_HINTS = {"code", "github.com", "repository", "repo"}

_IMPLEMENTATION_CATEGORIES = {"github_repo", "github_release"}
_PAPER_OR_MODEL_CATEGORIES = {"research_paper", "huggingface_model"}

_SOURCE_RELIABILITY = {
    "github": 10,
    "huggingface": 9,
    "arxiv": 9,
    "official_blog": 9,
    "hacker_news": 6,
}
_DEFAULT_SOURCE_RELIABILITY = 4


@dataclass
class ScoringInput:
    title: str
    summary: str
    category: str
    source_slug: str
    published_at: datetime | None
    metrics: dict = field(default_factory=dict)


@dataclass
class ScoreResult:
    total: float
    breakdown: dict[str, float]
    potential_label: str


def _count_keyword_hits(text: str, keywords: set[str]) -> int:
    return sum(1 for keyword in keywords if keyword in text)


def _bi_relevance(text: str) -> float:
    hits = _count_keyword_hits(text, _BI_KEYWORDS)
    if hits >= 2:
        return 25
    if hits == 1:
        return 15
    return 0


def _ai_engineering_value(text: str) -> float:
    hits = _count_keyword_hits(text, _AI_ENGINEERING_KEYWORDS)
    if hits >= 2:
        return 25
    if hits == 1:
        return 15
    return 0


def _implementation_potential(item: ScoringInput, text: str) -> float:
    if item.category in _IMPLEMENTATION_CATEGORIES or _count_keyword_hits(text, _TUTORIAL_KEYWORDS) >= 1:
        return 15
    if item.category in _PAPER_OR_MODEL_CATEGORIES and _count_keyword_hits(text, _LINKED_CODE_HINTS) >= 1:
        return 7
    return 0


def _recency(published_at: datetime | None) -> float:
    if published_at is None:
        return 5
    age_days = (now_utc() - published_at).total_seconds() / 86400
    if age_days <= 1:
        return 15
    if age_days <= 7:
        return 10
    if age_days <= 30:
        return 5
    return 0


def _source_reliability(source_slug: str) -> float:
    for prefix, score in _SOURCE_RELIABILITY.items():
        if source_slug.startswith(prefix):
            return score
    return _DEFAULT_SOURCE_RELIABILITY


def _adoption(metrics: dict) -> float:
    value = metrics.get("stars", metrics.get("points"))
    if value is None:
        return 0
    if value >= 500:
        return 10
    if value >= 100:
        return 6
    if value >= 10:
        return 3
    return 1


def score_discovery(item: ScoringInput) -> ScoreResult:
    text = f"{item.title} {item.summary}".lower()

    breakdown = {
        "bi_relevance": _bi_relevance(text),
        "ai_engineering_value": _ai_engineering_value(text),
        "implementation_potential": _implementation_potential(item, text),
        "recency": _recency(item.published_at),
        "source_reliability": _source_reliability(item.source_slug),
        "adoption": _adoption(item.metrics),
    }
    total = sum(breakdown.values())

    implementation_score = breakdown["implementation_potential"]
    if implementation_score >= 15:
        potential_label = "high"
    elif implementation_score >= 7:
        potential_label = "medium"
    else:
        potential_label = "low"

    return ScoreResult(total=total, breakdown=breakdown, potential_label=potential_label)

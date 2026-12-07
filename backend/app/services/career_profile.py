from __future__ import annotations

from datetime import datetime, timezone
import re
from typing import Any

from sqlalchemy import case, func, literal, or_
from sqlalchemy.sql.elements import ColumnElement

from app.models.discovery import Discovery
_INTEREST_TERMS: dict[str, tuple[str, ...]] = {
    "power bi": ("power bi", "powerbi", "dax", "power query", "fabric"),
    "dax": ("dax", "calculation group", "semantic model", "power bi"),
    "sql": ("sql", "query", "warehouse", "database", "bigquery", "postgres"),
    "python": ("python", "pandas", "polars", "jupyter", "fastapi"),
    "data engineering": ("data engineering", "etl", "pipeline", "orchestration", "warehouse"),
    "bigquery": ("bigquery", "google cloud", "gcp", "data warehouse"),
    "azure": ("azure", "microsoft fabric", "synapse", "data factory"),
    "analytics engineering": ("analytics engineering", "dbt", "data transformation", "semantic layer"),
    "generative ai": ("generative ai", "llm", "large language model", "rag", "prompt"),
    "ai agents": ("agent", "agents", "agentic", "tool use", "mcp"),
    "mcp": ("mcp", "model context protocol"),
    "ollama": ("ollama", "local llm", "qwen", "openclaw"),
    "data visualization": ("visualization", "dashboard", "reporting", "kpi"),
    "business intelligence": ("business intelligence", "bi ", "reporting", "dashboard", "semantic"),
    "api data extraction": ("api", "data extraction", "integration", "connector"),
}


def default_career_interests() -> list[dict[str, Any]]:
    return [
        {"name": "Power BI", "level": "competent", "priority": 5},
        {"name": "DAX", "level": "competent", "priority": 5},
        {"name": "Business Intelligence", "level": "competent", "priority": 5},
        {"name": "SQL", "level": "competent", "priority": 5},
        {"name": "Python", "level": "developing", "priority": 4},
        {"name": "Data Engineering", "level": "developing", "priority": 4},
        {"name": "BigQuery", "level": "developing", "priority": 4},
        {"name": "Azure", "level": "developing", "priority": 4},
        {"name": "Analytics Engineering", "level": "developing", "priority": 4},
        {"name": "Generative AI", "level": "developing", "priority": 5},
        {"name": "AI Agents", "level": "beginner", "priority": 4},
        {"name": "MCP", "level": "beginner", "priority": 4},
        {"name": "Ollama", "level": "beginner", "priority": 3},
        {"name": "Data Visualization", "level": "competent", "priority": 4},
        {"name": "API Data Extraction", "level": "developing", "priority": 3},
    ]


def career_match(discovery: Any, interests: list[dict[str, Any]]) -> dict[str, Any]:
    text = f"{discovery.title} {discovery.summary} {discovery.category}".casefold()
    matched: list[tuple[str, int, str]] = []
    for interest in interests:
        name = str(interest.get("name", "")).strip()
        priority = int(interest.get("priority", 3))
        names = _INTEREST_TERMS.get(name.casefold(), (name.casefold(),))
        terms = tuple(term for term in names if term)
        match = next((term for term in terms if _term_matches(text, term)), None)
        if match:
            matched.append((name, priority, match))
    matched.sort(key=lambda value: (-value[1], value[0].casefold()))
    points = min(100, sum(priority * 12 for _, priority, _ in matched))
    if matched:
        names = ", ".join(name for name, _, _ in matched[:3])
        reason = f"Matches your selected interests: {names}."
    else:
        reason = "No direct match to your selected interests; consider it only if the topic is useful to your current work."

    category = str(discovery.category).casefold()
    if category in {"github_repo", "github_release"}:
        action = "Explore"
        effort = 45
    elif "paper" in category:
        action = "Read"
        effort = 30
    elif "blog" in category or "article" in category:
        action = "Read"
        effort = 20
    elif "podcast" in category:
        action = "Listen"
        effort = 30
    else:
        action = "Read"
        effort = 15
    effort = max(10, min(120, effort + max(0, len(str(discovery.summary)) // 120)))
    published_at = discovery.published_at
    if published_at is None:
        age_label = "Publication date unavailable"
        is_stale = True
    else:
        if published_at.tzinfo is None:
            published_at = published_at.replace(tzinfo=timezone.utc)
        age_days = (datetime.now(timezone.utc) - published_at.astimezone(timezone.utc)).days
        if age_days <= 1:
            age_label = "Recent"
        elif age_days <= 14:
            age_label = f"{age_days} days old"
        else:
            age_label = f"{age_days} days old"
        is_stale = age_days > 30

    return {
        "career_relevance_score": points,
        "career_relevance_reason": reason,
        "matched_interests": [name for name, _, _ in matched],
        "recommended_action": action if points > 0 else "Ignore",
        "estimated_learning_minutes": effort,
        "age_label": age_label,
        "is_stale": is_stale,
    }


def career_score_expression(interests: list[dict[str, Any]]) -> ColumnElement:
    return sum(
        (
            case(
                (
                    or_(
                        *(
                            condition
                            for term in _INTEREST_TERMS.get(
                                str(interest.get("name", "")).casefold(),
                                (str(interest.get("name", "")).casefold(),),
                            )
                            if len(term) >= 3
                            for condition in (
                                func.lower(Discovery.title).like(f"%{term}%"),
                                func.lower(Discovery.summary).like(f"%{term}%"),
                                func.lower(Discovery.category).like(f"%{term}%"),
                            )
                        ),
                    ),
                    int(interest.get("priority", 3)) * 12,
                ),
                else_=0,
            )
            for interest in interests
            if str(interest.get("name", "")).strip()
        ),
        literal(0),
    )


def _term_matches(text: str, term: str) -> bool:
    if len(term) < 4:
        return re.search(rf"(?<![a-z0-9]){re.escape(term)}(?![a-z0-9])", text) is not None
    return term in text

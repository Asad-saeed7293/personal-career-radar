from __future__ import annotations

import httpx
from sqlalchemy.orm import Session

from app.models.discovery import Discovery
from app.repositories.discovery_repo import DiscoveryRepo
from app.schemas.discovery_schemas import RefreshSummary, SourceRunSummary
from app.services.collectors.arxiv import ArxivCollector
from app.services.collectors.base import Collector, CollectorError
from app.services.collectors.github import GitHubCollector
from app.services.collectors.hacker_news import HackerNewsCollector
from app.services.collectors.huggingface import HuggingFaceCollector
from app.services.dedup import content_hash, is_duplicate
from app.services.scoring import ScoringInput, score_discovery
from app.utils.timezone import now_utc

_SOURCE_META = {
    "hacker_news": {"name": "Hacker News", "kind": "news", "base_url": "https://news.ycombinator.com"},
    "arxiv": {"name": "arXiv", "kind": "research", "base_url": "https://arxiv.org"},
    "github": {"name": "GitHub", "kind": "code", "base_url": "https://github.com"},
    "huggingface": {"name": "Hugging Face", "kind": "models", "base_url": "https://huggingface.co"},
}


def default_collectors() -> list[Collector]:
    return [HackerNewsCollector(), ArxivCollector(), GitHubCollector(), HuggingFaceCollector()]


async def run_discovery_refresh(db: Session, collectors: list[Collector] | None = None) -> RefreshSummary:
    collectors = collectors if collectors is not None else default_collectors()
    repo = DiscoveryRepo(db)
    hash_to_id, existing_urls = repo.existing_hash_to_id_and_urls()
    existing_hashes = set(hash_to_id.keys())

    run_summaries: list[SourceRunSummary] = []
    total_new = 0

    async with httpx.AsyncClient() as client:
        for collector in collectors:
            meta = _SOURCE_META.get(collector.slug, {"name": collector.slug, "kind": "other", "base_url": ""})
            source = repo.get_or_create_source(collector.slug, meta["name"], meta["kind"], meta["base_url"])
            started_at = now_utc()

            try:
                raw_items = await collector.collect(client)
            except CollectorError as exc:
                repo.record_source_run(
                    source_id=source.id,
                    started_at=started_at,
                    finished_at=now_utc(),
                    status="failed",
                    items_found=0,
                    items_new=0,
                    error_message=exc.message,
                )
                run_summaries.append(
                    SourceRunSummary(
                        source_slug=collector.slug,
                        status="failed",
                        items_found=0,
                        items_new=0,
                        error_message=exc.message,
                    )
                )
                continue

            new_count = 0
            for raw in raw_items:
                if is_duplicate(raw, existing_hashes, existing_urls):
                    h = content_hash(raw)
                    if h in hash_to_id:
                        repo.touch_last_seen(hash_to_id[h], now_utc())
                    continue

                score_result = score_discovery(
                    ScoringInput(
                        title=raw.title,
                        summary=raw.summary,
                        category=raw.category,
                        source_slug=raw.source_slug,
                        published_at=raw.published_at,
                        metrics=raw.metrics,
                    )
                )
                now = now_utc()
                discovery = Discovery(
                    source_id=source.id,
                    external_id=raw.external_id,
                    title=raw.title,
                    url=raw.url,
                    content_hash=content_hash(raw),
                    category=raw.category,
                    published_at=raw.published_at,
                    first_seen_at=now,
                    last_seen_at=now,
                    summary=raw.summary or raw.title,
                    relevance_score=score_result.total,
                    score_breakdown=score_result.breakdown,
                    implementation_potential=score_result.potential_label,
                    raw_metadata=raw.raw_metadata,
                )
                repo.add_discovery(discovery)
                existing_hashes.add(discovery.content_hash)
                existing_urls.add(discovery.url)
                hash_to_id[discovery.content_hash] = discovery.id
                new_count += 1
                total_new += 1

            repo.record_source_run(
                source_id=source.id,
                started_at=started_at,
                finished_at=now_utc(),
                status="success",
                items_found=len(raw_items),
                items_new=new_count,
                error_message=None,
            )
            run_summaries.append(
                SourceRunSummary(
                    source_slug=collector.slug, status="success", items_found=len(raw_items), items_new=new_count
                )
            )

    db.commit()
    return RefreshSummary(runs=run_summaries, total_new=total_new)

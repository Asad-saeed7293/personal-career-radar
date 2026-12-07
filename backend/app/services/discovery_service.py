from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.discovery import Discovery, Source, SourceRun
from app.repositories.discovery_repo import DiscoveryRepo
from app.schemas.discovery_schemas import RefreshSummary, SourceRunSummary
from app.services.collectors.arxiv import ArxivCollector
from app.services.collectors.base import Collector, CollectorError, RawDiscovery
from app.services.collectors.github import GitHubCollector
from app.services.collectors.hacker_news import HackerNewsCollector
from app.services.collectors.huggingface import HuggingFaceCollector
from app.services.collectors.official_blogs import official_blog_collectors
from app.services.dedup import content_hash, is_duplicate
from app.services.scoring import ScoringInput, score_discovery
from app.utils.url_safety import is_safe_external_url
from app.utils.timezone import now_utc

logger = logging.getLogger(__name__)
_COLLECTOR_CONCURRENCY = 4
_RATE_LIMIT_COOLDOWN = timedelta(minutes=30)

_SOURCE_META = {
    "hacker_news": {"name": "Hacker News", "kind": "news", "base_url": "https://news.ycombinator.com"},
    "arxiv": {"name": "arXiv", "kind": "research", "base_url": "https://arxiv.org"},
    "github": {"name": "GitHub", "kind": "code", "base_url": "https://github.com"},
    "huggingface": {"name": "Hugging Face", "kind": "models", "base_url": "https://huggingface.co"},
    "openai_news": {"name": "OpenAI News", "kind": "news", "base_url": "https://openai.com/news"},
    "google_ai_blog": {"name": "Google AI Blog", "kind": "news", "base_url": "https://blog.google/technology/ai"},
    "power_bi_blog": {"name": "Power BI Blog", "kind": "product_updates", "base_url": "https://powerbi.microsoft.com/en-us/blog"},
    "fabric_blog": {"name": "Microsoft Fabric Blog", "kind": "product_updates", "base_url": "https://blog.fabric.microsoft.com"},
    "dbt_blog": {"name": "dbt Blog", "kind": "engineering_blog", "base_url": "https://www.getdbt.com/blog"},
    "azure_blog": {"name": "Microsoft Azure Blog", "kind": "product_updates", "base_url": "https://azure.microsoft.com/en-us/blog"},
    "changelog_podcast": {"name": "The Changelog Podcast", "kind": "podcast", "base_url": "https://changelog.com/podcast"},
    "talkpython_podcast": {"name": "Talk Python To Me", "kind": "podcast", "base_url": "https://talkpython.fm/episodes"},
}


def default_collectors() -> list[Collector]:
    return [
        HackerNewsCollector(),
        ArxivCollector(),
        GitHubCollector(),
        HuggingFaceCollector(),
        *official_blog_collectors(),
    ]


async def run_discovery_refresh(db: Session, collectors: list[Collector] | None = None) -> RefreshSummary:
    collectors = collectors if collectors is not None else default_collectors()
    repo = DiscoveryRepo(db)
    hash_to_id, existing_urls = repo.existing_hash_to_id_and_urls()
    existing_hashes = set(hash_to_id.keys())

    run_summaries: list[SourceRunSummary] = []
    total_new = 0

    prepared: list[tuple[Collector, Source, datetime]] = []
    for collector in collectors:
        meta = _SOURCE_META.get(collector.slug, {"name": collector.slug, "kind": "other", "base_url": ""})
        source = repo.get_or_create_source(collector.slug, meta["name"], meta["kind"], meta["base_url"])
        started_at = now_utc()
        latest_run = db.execute(
            select(SourceRun).where(SourceRun.source_id == source.id).order_by(SourceRun.started_at.desc()).limit(1)
        ).scalar_one_or_none()
        if (
            latest_run
            and latest_run.status == "failed"
            and latest_run.error_message
            and "HTTP 429" in latest_run.error_message
        ):
            last_attempt = latest_run.started_at
            if last_attempt.tzinfo is None:
                last_attempt = last_attempt.replace(tzinfo=timezone.utc)
            retry_at = last_attempt + _RATE_LIMIT_COOLDOWN
            if started_at < retry_at:
                message = f"Cooling down after HTTP 429 until {retry_at.isoformat()}."
                run_summaries.append(
                    SourceRunSummary(
                        source_slug=collector.slug,
                        status="cooldown",
                        items_found=0,
                        items_new=0,
                        error_message=message,
                    )
                )
                continue
        prepared.append((collector, source, started_at))

    semaphore = asyncio.Semaphore(_COLLECTOR_CONCURRENCY)

    async def fetch(
        collector: Collector, client: httpx.AsyncClient
    ) -> tuple[list[RawDiscovery], CollectorError | None]:
        async with semaphore:
            try:
                return await collector.collect(client), None
            except CollectorError as exc:
                return [], exc
            except Exception as exc:
                logger.error("Collector %s failed unexpectedly (%s)", collector.slug, type(exc).__name__)
                return [], CollectorError(collector.slug, f"collector failed unexpectedly ({type(exc).__name__})")

    limits = httpx.Limits(max_connections=8, max_keepalive_connections=4)
    async with httpx.AsyncClient(limits=limits) as client:
        results = await asyncio.gather(*(fetch(collector, client) for collector, _, _ in prepared))

    for (collector, source, started_at), (raw_items, error) in zip(prepared, results, strict=True):
        if error is not None:
            repo.record_source_run(
                source_id=source.id,
                started_at=started_at,
                finished_at=now_utc(),
                status="failed",
                items_found=0,
                items_new=0,
                error_message=error.message,
            )
            run_summaries.append(
                SourceRunSummary(
                    source_slug=collector.slug,
                    status="failed",
                    items_found=0,
                    items_new=0,
                    error_message=error.message,
                )
            )
            continue

        new_count = 0
        for raw in raw_items:
            if not is_safe_external_url(raw.url):
                continue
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

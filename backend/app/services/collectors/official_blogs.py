from __future__ import annotations

from datetime import datetime, timezone

import feedparser
import httpx

from app.services.collectors.base import CollectorError, RawDiscovery, get_with_retry

_FEEDS = (
    ("openai_news", "OpenAI News", "https://openai.com/news/rss.xml"),
    (
        "google_ai_blog",
        "Google AI Blog",
        "https://blog.google/innovation-and-ai/models-and-research/google-labs/rss/",
    ),
    ("power_bi_blog", "Power BI Blog", "https://powerbi.microsoft.com/en-us/blog/feed/"),
    ("fabric_blog", "Microsoft Fabric Blog", "https://blog.fabric.microsoft.com/en-us/blog/feed/"),
    ("dbt_blog", "dbt Blog", "https://www.getdbt.com/blog/feed.xml"),
    ("azure_blog", "Microsoft Azure Blog", "https://azure.microsoft.com/en-us/blog/feed/"),
    ("changelog_podcast", "The Changelog Podcast", "https://changelog.com/podcast/feed"),
    ("talkpython_podcast", "Talk Python To Me", "https://talkpython.fm/episodes/rss"),
)


class OfficialBlogCollector:
    def __init__(self, slug: str, name: str, feed_url: str):
        self.slug = slug
        self.name = name
        self.feed_url = feed_url

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        response = await get_with_retry(client, self.feed_url, self.slug, timeout=12.0)
        feed = feedparser.parse(response.text)
        if getattr(feed, "bozo", False) and not feed.entries:
            raise CollectorError(self.slug, "upstream returned an invalid RSS/Atom feed")

        items: list[RawDiscovery] = []
        for entry in feed.entries[:30]:
            title = entry.get("title", "").strip()
            url = entry.get("link", "").strip()
            if not title or not url:
                continue
            published_at = None
            parsed = entry.get("published_parsed") or entry.get("updated_parsed")
            if parsed:
                published_at = datetime(*parsed[:6], tzinfo=timezone.utc)
            podcast = self.slug.endswith("_podcast")
            summary = entry.get("summary", "").strip()[:2048]
            if podcast and not any(
                term in f"{title} {summary}".casefold()
                for term in ("data", "analytics", "python", "sql", "ai", "machine learning", "engineering")
            ):
                continue
            items.append(
                RawDiscovery(
                    external_id=entry.get("id") or url,
                    title=title,
                    url=url,
                    source_slug=self.slug,
                    category="podcast_episode" if podcast else "engineering_blog",
                    published_at=published_at,
                    summary=summary,
                    metrics={},
                    raw_metadata={
                        "publisher": self.name,
                        "show": self.name if podcast else None,
                        "feed_url": self.feed_url,
                        "metadata_available": bool(parsed),
                    },
                )
            )
        return items


def official_blog_collectors() -> list[OfficialBlogCollector]:
    return [OfficialBlogCollector(slug, name, url) for slug, name, url in _FEEDS]

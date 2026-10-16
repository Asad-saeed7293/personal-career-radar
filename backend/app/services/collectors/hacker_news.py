from __future__ import annotations

from datetime import datetime, timezone

import httpx

from app.services.collectors.base import CollectorError, RawDiscovery

_TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
_MAX_ITEMS_TO_SCAN = 30
_AI_KEYWORDS = (
    "ai",
    "llm",
    "gpt",
    "machine learning",
    "neural",
    "agent",
    "openai",
    "anthropic",
    "claude",
    "transformer",
    "rag",
    "embedding",
)


class HackerNewsCollector:
    slug = "hacker_news"

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        try:
            response = await client.get(_TOP_STORIES_URL, timeout=10.0)
            response.raise_for_status()
            story_ids = response.json()[:_MAX_ITEMS_TO_SCAN]

            items: list[RawDiscovery] = []
            for story_id in story_ids:
                item_response = await client.get(_ITEM_URL.format(item_id=story_id), timeout=10.0)
                item_response.raise_for_status()
                item = item_response.json()
                if not item or item.get("type") != "story" or not item.get("url"):
                    continue
                title = item.get("title", "")
                if not any(keyword in title.lower() for keyword in _AI_KEYWORDS):
                    continue
                items.append(
                    RawDiscovery(
                        external_id=str(item["id"]),
                        title=title,
                        url=item["url"],
                        source_slug=self.slug,
                        category="hacker_news",
                        published_at=(
                            datetime.fromtimestamp(item["time"], tz=timezone.utc) if item.get("time") else None
                        ),
                        summary="",
                        metrics={"points": item.get("score", 0)},
                        raw_metadata=item,
                    )
                )
            return items
        except httpx.HTTPError as exc:
            raise CollectorError(self.slug, str(exc)) from exc

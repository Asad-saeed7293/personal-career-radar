from __future__ import annotations

from datetime import datetime, timezone
import re

import httpx

from app.services.collectors.base import CollectorError, RawDiscovery, get_with_retry

_TOP_STORIES_URL = "https://hacker-news.firebaseio.com/v0/topstories.json"
_ITEM_URL = "https://hacker-news.firebaseio.com/v0/item/{item_id}.json"
_MAX_ITEMS_TO_SCAN = 30
_AI_KEYWORD_PATTERN = re.compile(
    r"\bai\b|\bllm\b|\bgpt\b|\bml\b|\brag\b|machine learning|neural|agent|openai|anthropic|claude|"
    r"transformer|embedding",
    re.IGNORECASE,
)


class HackerNewsCollector:
    slug = "hacker_news"

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        try:
            response = await get_with_retry(client, _TOP_STORIES_URL, self.slug, timeout=10.0)
            payload = response.json()
            if not isinstance(payload, list):
                raise CollectorError(self.slug, "top stories response was not a list")
            story_ids = payload[:_MAX_ITEMS_TO_SCAN]

            items: list[RawDiscovery] = []
            for story_id in story_ids:
                item_response = await get_with_retry(
                    client, _ITEM_URL.format(item_id=story_id), self.slug, timeout=10.0
                )
                item = item_response.json()
                if not isinstance(item, dict):
                    continue
                if not item or item.get("type") != "story" or not item.get("url"):
                    continue
                title = item.get("title", "")
                if not isinstance(title, str) or not _AI_KEYWORD_PATTERN.search(title):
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
        except (ValueError, TypeError, KeyError) as exc:
            raise CollectorError(self.slug, "upstream returned malformed JSON") from exc

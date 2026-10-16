from __future__ import annotations

from datetime import datetime, timezone

import feedparser
import httpx

from app.services.collectors.base import CollectorError, RawDiscovery

_ARXIV_API_URL = "http://export.arxiv.org/api/query"
_SEARCH_QUERY = "cat:cs.AI+OR+cat:cs.CL+OR+cat:cs.LG"
_MAX_RESULTS = 30


class ArxivCollector:
    slug = "arxiv"

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        try:
            response = await client.get(
                _ARXIV_API_URL,
                params={
                    "search_query": _SEARCH_QUERY,
                    "sortBy": "submittedDate",
                    "sortOrder": "descending",
                    "max_results": _MAX_RESULTS,
                },
                timeout=15.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise CollectorError(self.slug, str(exc)) from exc

        feed = feedparser.parse(response.text)
        items: list[RawDiscovery] = []
        for entry in feed.entries:
            published_at = None
            if getattr(entry, "published_parsed", None):
                published_at = datetime(*entry.published_parsed[:6], tzinfo=timezone.utc)
            items.append(
                RawDiscovery(
                    external_id=entry.get("id"),
                    title=entry.get("title", "").replace("\n", " ").strip(),
                    url=entry.get("link", entry.get("id", "")),
                    source_slug=self.slug,
                    category="research_paper",
                    published_at=published_at,
                    summary=entry.get("summary", "").replace("\n", " ").strip(),
                    metrics={},
                    raw_metadata={"authors": [a.get("name") for a in entry.get("authors", [])]},
                )
            )
        return items

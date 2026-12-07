from __future__ import annotations

import asyncio
import time
from datetime import datetime, timezone

import feedparser
import httpx

from app.services.collectors.base import CollectorError, RawDiscovery

_ARXIV_API_URL = "https://export.arxiv.org/api/query"
_SEARCH_QUERY = "cat:cs.AI OR cat:cs.CL OR cat:cs.LG"
_MAX_RESULTS = 30
_MIN_REQUEST_INTERVAL = 3.0


def _monotonic() -> float:
    return time.monotonic()


async def _sleep(seconds: float) -> None:
    await asyncio.sleep(seconds)


class ArxivCollector:
    slug = "arxiv"
    _request_lock = asyncio.Lock()
    _last_request_completed_at: float | None = None

    async def _get_response(self, client: httpx.AsyncClient) -> httpx.Response:
        cls = type(self)
        async with cls._request_lock:
            if cls._last_request_completed_at is not None:
                elapsed = _monotonic() - cls._last_request_completed_at
                remaining = _MIN_REQUEST_INTERVAL - elapsed
                if remaining > 0:
                    await _sleep(remaining)

            try:
                return await client.get(
                    _ARXIV_API_URL,
                    params={
                        "search_query": _SEARCH_QUERY,
                        "sortBy": "submittedDate",
                        "sortOrder": "descending",
                        "max_results": _MAX_RESULTS,
                    },
                    headers={"User-Agent": "PersonalCareerRadar/1.0 (public research feed collector)"},
                    timeout=15.0,
                    follow_redirects=True,
                )
            finally:
                cls._last_request_completed_at = _monotonic()

    async def _fetch(self, client: httpx.AsyncClient) -> httpx.Response:
        for attempt in range(2):
            try:
                response = await self._get_response(client)
            except httpx.TimeoutException as exc:
                if attempt == 0:
                    continue
                raise CollectorError(self.slug, "request timed out after a bounded retry") from exc
            except httpx.RequestError as exc:
                if attempt == 0:
                    continue
                raise CollectorError(self.slug, f"network request failed ({type(exc).__name__})") from exc

            if response.status_code == 429:
                raise CollectorError(self.slug, "upstream rate limit reached (HTTP 429)")
            if response.status_code in {500, 502, 503, 504} and attempt == 0:
                continue
            try:
                response.raise_for_status()
            except httpx.HTTPStatusError as exc:
                raise CollectorError(self.slug, f"upstream request failed (HTTP {response.status_code})") from exc
            return response

        raise CollectorError(self.slug, "request failed after a bounded retry")

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        response = await self._fetch(client)

        feed = feedparser.parse(response.text)
        if getattr(feed, "bozo", False) and not feed.entries:
            raise CollectorError(self.slug, "upstream returned an invalid Atom feed")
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

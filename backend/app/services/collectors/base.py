from __future__ import annotations

import asyncio
from datetime import datetime
from typing import Protocol

import httpx
from pydantic import BaseModel


class RawDiscovery(BaseModel):
    external_id: str | None = None
    title: str
    url: str
    source_slug: str
    category: str
    published_at: datetime | None = None
    summary: str = ""
    metrics: dict = {}
    raw_metadata: dict = {}


class CollectorError(Exception):
    def __init__(self, slug: str, message: str):
        self.slug = slug
        self.message = message
        super().__init__(f"{slug}: {message}")


async def get_with_retry(
    client: httpx.AsyncClient,
    url: str,
    slug: str,
    *,
    timeout: float,
    params: dict | None = None,
    headers: dict | None = None,
    allow_not_found: bool = False,
) -> httpx.Response:
    for attempt in range(2):
        try:
            response = await client.get(
                url,
                params=params,
                headers=headers,
                timeout=timeout,
                follow_redirects=True,
            )
        except httpx.TimeoutException as exc:
            if attempt == 0:
                await asyncio.sleep(0.25)
                continue
            raise CollectorError(slug, "request timed out after a bounded retry") from exc
        except httpx.RequestError as exc:
            if attempt == 0:
                await asyncio.sleep(0.25)
                continue
            raise CollectorError(slug, f"network request failed ({type(exc).__name__})") from exc

        if response.status_code == 404 and allow_not_found:
            return response
        if response.status_code == 429:
            raise CollectorError(slug, "upstream rate limit reached (HTTP 429)")
        if response.status_code in {500, 502, 503, 504} and attempt == 0:
            await asyncio.sleep(0.5)
            continue
        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise CollectorError(slug, f"upstream request failed (HTTP {response.status_code})") from exc
        return response

    raise CollectorError(slug, "request failed after a bounded retry")


class Collector(Protocol):
    slug: str

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]: ...

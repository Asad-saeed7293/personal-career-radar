from __future__ import annotations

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


class Collector(Protocol):
    slug: str

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]: ...

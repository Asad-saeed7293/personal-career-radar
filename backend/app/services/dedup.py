import hashlib
import re
from urllib.parse import urlparse

from app.services.collectors.base import RawDiscovery


def _normalize_title(title: str) -> str:
    return re.sub(r"\s+", " ", title.strip().lower())


def _normalize_url_path(url: str) -> str:
    parsed = urlparse(url)
    return f"{parsed.netloc.lower()}{parsed.path.rstrip('/').lower()}"


def content_hash(item: RawDiscovery) -> str:
    normalized = f"{_normalize_title(item.title)}|{_normalize_url_path(item.url)}"
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()


def is_duplicate(item: RawDiscovery, existing_hashes: set[str], existing_urls: set[str]) -> bool:
    return content_hash(item) in existing_hashes or item.url in existing_urls

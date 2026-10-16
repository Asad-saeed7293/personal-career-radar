from app.services.collectors.base import RawDiscovery
from app.services.dedup import content_hash, is_duplicate


def _item(title: str, url: str) -> RawDiscovery:
    return RawDiscovery(title=title, url=url, source_slug="github", category="github_repo")


def test_same_title_different_query_string_hashes_identically():
    a = content_hash(_item("Cool Repo", "https://example.com/repo?utm_source=hn"))
    b = content_hash(_item("Cool Repo", "https://example.com/repo?utm_source=twitter"))
    assert a == b


def test_case_and_whitespace_insensitive_title_hashes_identically():
    a = content_hash(_item("  Cool   Repo  ", "https://example.com/repo"))
    b = content_hash(_item("cool repo", "https://example.com/repo"))
    assert a == b


def test_different_items_hash_differently():
    a = content_hash(_item("Cool Repo", "https://example.com/repo"))
    b = content_hash(_item("Other Repo", "https://example.com/other"))
    assert a != b


def test_is_duplicate_true_when_hash_or_url_already_seen():
    item = _item("Cool Repo", "https://example.com/repo")
    h = content_hash(item)
    assert is_duplicate(item, existing_hashes={h}, existing_urls=set()) is True
    assert is_duplicate(item, existing_hashes=set(), existing_urls={item.url}) is True
    assert is_duplicate(item, existing_hashes=set(), existing_urls=set()) is False

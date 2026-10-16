from __future__ import annotations

from datetime import datetime, timedelta, timezone

import httpx

from app.config import get_settings
from app.services.collectors.base import CollectorError, RawDiscovery

_SEARCH_URL = "https://api.github.com/search/repositories"
_RELEASE_URL = "https://api.github.com/repos/{repo}/releases/latest"
_WATCHED_REPOS = [
    "langchain-ai/langchain",
    "huggingface/transformers",
    "openai/openai-python",
    "anthropics/anthropic-sdk-python",
    "microsoft/autogen",
]
_SEARCH_KEYWORDS = "ai agent OR llm OR rag OR embeddings"


def _auth_headers() -> dict:
    token = get_settings().github_token
    return {"Authorization": f"Bearer {token}"} if token else {}


class GitHubCollector:
    slug = "github"

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        items: list[RawDiscovery] = []
        items.extend(await self._collect_trending(client))
        items.extend(await self._collect_releases(client))
        return items

    async def _collect_trending(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        created_after = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%d")
        query = f"{_SEARCH_KEYWORDS} created:>{created_after}"
        try:
            response = await client.get(
                _SEARCH_URL,
                params={"q": query, "sort": "stars", "order": "desc", "per_page": 30},
                headers=_auth_headers(),
                timeout=15.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise CollectorError(self.slug, str(exc)) from exc

        results: list[RawDiscovery] = []
        for repo in response.json().get("items", []):
            published_at = None
            if repo.get("created_at"):
                published_at = datetime.fromisoformat(repo["created_at"].replace("Z", "+00:00"))
            results.append(
                RawDiscovery(
                    external_id=str(repo["id"]),
                    title=repo["full_name"],
                    url=repo["html_url"],
                    source_slug=self.slug,
                    category="github_repo",
                    published_at=published_at,
                    summary=repo.get("description") or "",
                    metrics={"stars": repo.get("stargazers_count", 0)},
                    raw_metadata=repo,
                )
            )
        return results

    async def _collect_releases(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        results: list[RawDiscovery] = []
        for repo in _WATCHED_REPOS:
            try:
                response = await client.get(
                    _RELEASE_URL.format(repo=repo),
                    headers=_auth_headers(),
                    timeout=15.0,
                )
                if response.status_code == 404:
                    continue
                response.raise_for_status()
            except httpx.HTTPError as exc:
                raise CollectorError(self.slug, str(exc)) from exc

            release = response.json()
            published_at = None
            if release.get("published_at"):
                published_at = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
            results.append(
                RawDiscovery(
                    external_id=str(release["id"]),
                    title=f"{repo} {release.get('tag_name', '')}",
                    url=release["html_url"],
                    source_slug=self.slug,
                    category="github_release",
                    published_at=published_at,
                    summary=(release.get("body") or "")[:2000],
                    metrics={},
                    raw_metadata=release,
                )
            )
        return results

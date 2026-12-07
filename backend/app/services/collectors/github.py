from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone

import httpx

from app.config import get_settings
from app.services.collectors.base import CollectorError, RawDiscovery, get_with_retry

_SEARCH_URL = "https://api.github.com/search/repositories"
_RELEASE_URL = "https://api.github.com/repos/{repo}/releases/latest"
_WATCHED_REPOS = [
    "langchain-ai/langchain",
    "huggingface/transformers",
    "openai/openai-python",
    "anthropics/anthropic-sdk-python",
    "microsoft/autogen",
    "microsoft/powerbi-desktop-samples",
    "microsoft/fabric-samples",
    "dbt-labs/dbt-core",
    "microsoft/semantic-link-labs",
]


def _auth_headers() -> dict[str, str]:
    token = get_settings().github_token
    return {"Authorization": f"Bearer {token}"} if token else {}


class GitHubCollector:
    slug = "github"

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        trending, releases = await asyncio.gather(
            self._collect_trending(client),
            self._collect_releases(client),
        )
        return [*trending, *releases]

    async def _collect_trending(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        created_after = (datetime.now(timezone.utc) - timedelta(days=14)).strftime("%Y-%m-%d")
        try:
            queries = (
                f"(powerbi OR fabric OR dax OR dbt OR sql OR analytics-engineering) in:name,description pushed:>{created_after}",
                f"(llm OR agent OR rag OR mcp OR data-engineering) in:name,description pushed:>{created_after}",
            )
            responses = await asyncio.gather(
                *(
                    get_with_retry(
                        client,
                        _SEARCH_URL,
                        self.slug,
                        params={"q": query, "sort": "updated", "order": "desc", "per_page": 20},
                        headers=_auth_headers(),
                        timeout=15.0,
                    )
                    for query in queries
                )
            )
            repositories_by_id: dict[str, dict] = {}
            for response in responses:
                payload = response.json()
                repositories = payload["items"]
                if not isinstance(repositories, list):
                    raise TypeError
                for repo in repositories:
                    if isinstance(repo, dict) and repo.get("id") is not None:
                        repositories_by_id[str(repo["id"])] = repo
            results: list[RawDiscovery] = []
            for repo in repositories_by_id.values():
                if not isinstance(repo, dict) or not repo.get("full_name") or not repo.get("html_url"):
                    continue
                published_at = None
                if repo.get("pushed_at"):
                    published_at = datetime.fromisoformat(repo["pushed_at"].replace("Z", "+00:00"))
                metadata = {
                    key: repo.get(key)
                    for key in (
                        "full_name", "description", "language", "stargazers_count", "forks_count",
                        "pushed_at", "created_at", "updated_at", "license", "topics", "html_url",
                    )
                }
                metadata["owner"] = (repo.get("owner") or {}).get("login")
                license_info = repo.get("license")
                metadata["license"] = license_info.get("spdx_id") if isinstance(license_info, dict) else None
                results.append(
                    RawDiscovery(
                        external_id=str(repo.get("id")) if repo.get("id") is not None else None,
                        title=repo["full_name"],
                        url=repo["html_url"],
                        source_slug=self.slug,
                        category="github_repo",
                        published_at=published_at,
                        summary=repo.get("description") or "",
                        metrics={"stars": repo.get("stargazers_count", 0)},
                        raw_metadata=metadata,
                    )
                )
            return results
        except (ValueError, TypeError, KeyError) as exc:
            raise CollectorError(self.slug, "repository search returned malformed JSON") from exc

    async def _collect_releases(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        async def collect_release(repo: str) -> RawDiscovery | None:
            response = await get_with_retry(
                client,
                _RELEASE_URL.format(repo=repo),
                self.slug,
                headers=_auth_headers(),
                timeout=15.0,
                allow_not_found=True,
            )
            if response.status_code == 404:
                return None
            try:
                release = response.json()
                if not release.get("id") or not release.get("html_url"):
                    return None
                published_at = None
                if release.get("published_at"):
                    published_at = datetime.fromisoformat(release["published_at"].replace("Z", "+00:00"))
                return RawDiscovery(
                    external_id=str(release["id"]),
                    title=f"{repo} {release.get('tag_name', '')}".strip(),
                    url=release["html_url"],
                    source_slug=self.slug,
                    category="github_release",
                    published_at=published_at,
                    summary=(release.get("body") or "")[:2000],
                    metrics={},
                    raw_metadata=release,
                )
            except (ValueError, TypeError, KeyError) as exc:
                raise CollectorError(self.slug, f"release data for {repo} was malformed") from exc

        results = await asyncio.gather(*(collect_release(repo) for repo in _WATCHED_REPOS))
        return [item for item in results if item is not None]

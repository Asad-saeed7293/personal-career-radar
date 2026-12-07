import asyncio
import httpx
import pytest
import respx

from app.config import Settings
import app.services.collectors.github as github_module
from app.services.collectors.base import CollectorError, get_with_retry
from app.services.collectors.arxiv import ArxivCollector
from app.services.collectors.github import GitHubCollector
from app.services.collectors.hacker_news import HackerNewsCollector
from app.services.collectors.huggingface import HuggingFaceCollector
from app.services.collectors.official_blogs import OfficialBlogCollector

ARXIV_FEED = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <entry>
    <id>http://arxiv.org/abs/2601.00001v1</id>
    <title>A Study of Retrieval Augmented Generation</title>
    <summary>We study RAG techniques for LLMs.</summary>
    <published>2026-01-01T00:00:00Z</published>
    <link href="http://arxiv.org/abs/2601.00001v1" rel="alternate"/>
  </entry>
</feed>"""


def test_github_uses_configured_bearer_token(monkeypatch):
    monkeypatch.setattr(github_module, "get_settings", lambda: Settings(github_token="test-token"))

    assert github_module._auth_headers() == {"Authorization": "Bearer test-token"}


@pytest.mark.asyncio
@respx.mock
async def test_hacker_news_collector_maps_ai_story_fields():
    respx.get("https://hacker-news.firebaseio.com/v0/topstories.json").mock(
        return_value=httpx.Response(200, json=[111])
    )
    respx.get("https://hacker-news.firebaseio.com/v0/item/111.json").mock(
        return_value=httpx.Response(
            200,
            json={
                "id": 111,
                "type": "story",
                "title": "New LLM agent framework released",
                "url": "https://example.com/llm-agent",
                "score": 250,
                "time": 1767225600,
            },
        )
    )
    async with httpx.AsyncClient() as client:
        items = await HackerNewsCollector().collect(client)

    assert len(items) == 1
    item = items[0]
    assert item.title == "New LLM agent framework released"
    assert item.url == "https://example.com/llm-agent"
    assert item.category == "hacker_news"
    assert item.source_slug == "hacker_news"
    assert item.metrics == {"points": 250}
    assert item.published_at is not None


@pytest.mark.asyncio
@respx.mock
async def test_hacker_news_collector_raises_collector_error_on_failure():
    respx.get("https://hacker-news.firebaseio.com/v0/topstories.json").mock(
        return_value=httpx.Response(500)
    )
    async with httpx.AsyncClient() as client:
        with pytest.raises(CollectorError):
            await HackerNewsCollector().collect(client)


@pytest.mark.asyncio
@respx.mock
async def test_hacker_news_does_not_match_ai_as_part_of_an_unrelated_word():
    respx.get("https://hacker-news.firebaseio.com/v0/topstories.json").mock(
        return_value=httpx.Response(200, json=[111])
    )
    respx.get("https://hacker-news.firebaseio.com/v0/item/111.json").mock(
        return_value=httpx.Response(
            200,
            json={"id": 111, "type": "story", "title": "Said topic without intelligence", "url": "https://example.com"},
        )
    )
    async with httpx.AsyncClient() as client:
        items = await HackerNewsCollector().collect(client)
    assert items == []


@pytest.mark.asyncio
@respx.mock
async def test_arxiv_collector_maps_paper_fields():
    route = respx.get("https://export.arxiv.org/api/query").mock(
        return_value=httpx.Response(200, text=ARXIV_FEED)
    )
    async with httpx.AsyncClient() as client:
        items = await ArxivCollector().collect(client)

    assert len(items) == 1
    item = items[0]
    assert item.title == "A Study of Retrieval Augmented Generation"
    assert item.category == "research_paper"
    assert item.source_slug == "arxiv"
    assert "RAG" in item.summary
    assert item.published_at is not None
    assert route.calls.last.request.url.params["search_query"] == (
        "cat:cs.AI OR cat:cs.CL OR cat:cs.LG"
    )


@pytest.mark.asyncio
@respx.mock
async def test_arxiv_collector_spaces_requests_by_three_seconds(monkeypatch):
    import app.services.collectors.arxiv as arxiv_module

    now = [100.0]
    waits: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        waits.append(seconds)
        now[0] += seconds

    monkeypatch.setattr(arxiv_module, "_monotonic", lambda: now[0])
    monkeypatch.setattr(arxiv_module, "_sleep", fake_sleep)
    monkeypatch.setattr(ArxivCollector, "_last_request_completed_at", None)
    monkeypatch.setattr(ArxivCollector, "_request_lock", asyncio.Lock())
    route = respx.get("https://export.arxiv.org/api/query").mock(
        return_value=httpx.Response(200, text=ARXIV_FEED)
    )

    async with httpx.AsyncClient() as client:
        await asyncio.gather(ArxivCollector().collect(client), ArxivCollector().collect(client))

    assert route.call_count == 2
    assert waits == [3.0]


@pytest.mark.asyncio
@respx.mock
async def test_arxiv_collector_raises_collector_error_on_timeout():
    respx.get("https://export.arxiv.org/api/query").mock(side_effect=httpx.TimeoutException("timed out"))
    async with httpx.AsyncClient() as client:
        with pytest.raises(CollectorError):
            await ArxivCollector().collect(client)


@pytest.mark.asyncio
@respx.mock
async def test_github_collector_maps_repo_and_release_fields():
    respx.get("https://api.github.com/search/repositories").mock(
        return_value=httpx.Response(
            200,
            json={
                "items": [
                    {
                        "id": 1,
                        "full_name": "octo/ai-agent-rag",
                        "html_url": "https://github.com/octo/ai-agent-rag",
                        "description": "An AI agent using RAG",
                        "created_at": "2026-01-01T00:00:00Z",
                        "stargazers_count": 777,
                    }
                ]
            },
        )
    )
    respx.get(url__regex=r"https://api\.github\.com/repos/.+/releases/latest").mock(
        return_value=httpx.Response(
            200,
            json={
                "id": 42,
                "tag_name": "v1.2.3",
                "html_url": "https://github.com/owner/repo/releases/tag/v1.2.3",
                "published_at": "2026-01-05T00:00:00Z",
                "body": "Release notes",
            },
        )
    )
    async with httpx.AsyncClient() as client:
        items = await GitHubCollector().collect(client)

    categories = {item.category for item in items}
    assert "github_repo" in categories
    assert "github_release" in categories

    repo_item = next(item for item in items if item.category == "github_repo")
    assert repo_item.title == "octo/ai-agent-rag"
    assert repo_item.metrics == {"stars": 777}

    release_item = next(item for item in items if item.category == "github_release")
    assert "v1.2.3" in release_item.title


@pytest.mark.asyncio
@respx.mock
async def test_github_collector_raises_collector_error_on_rate_limit():
    respx.get("https://api.github.com/search/repositories").mock(
        return_value=httpx.Response(403, json={"message": "rate limited"})
    )
    async with httpx.AsyncClient() as client:
        with pytest.raises(CollectorError):
            await GitHubCollector().collect(client)


@pytest.mark.asyncio
@respx.mock
async def test_huggingface_collector_maps_model_fields():
    respx.get("https://huggingface.co/api/models").mock(
        return_value=httpx.Response(
            200,
            json=[
                {
                    "id": "org/cool-model",
                    "likes": 123,
                    "downloads": 45678,
                    "pipeline_tag": "text-generation",
                    "createdAt": "2026-01-02T00:00:00.000Z",
                }
            ],
        )
    )
    async with httpx.AsyncClient() as client:
        items = await HuggingFaceCollector().collect(client)

    assert len(items) == 1
    item = items[0]
    assert item.title == "org/cool-model"
    assert item.url == "https://huggingface.co/org/cool-model"
    assert item.category == "huggingface_model"
    assert item.metrics == {"likes": 123, "downloads": 45678}


@pytest.mark.asyncio
@respx.mock
async def test_huggingface_collector_raises_collector_error_on_failure():
    respx.get("https://huggingface.co/api/models").mock(return_value=httpx.Response(500))
    async with httpx.AsyncClient() as client:
        with pytest.raises(CollectorError):
            await HuggingFaceCollector().collect(client)


@pytest.mark.asyncio
@respx.mock
async def test_official_openai_news_feed_maps_source_facts():
    respx.get("https://openai.com/news/rss.xml").mock(
        return_value=httpx.Response(
            200,
            text="""<?xml version="1.0"?><rss version="2.0"><channel><title>OpenAI News</title>
            <item><title>Research update</title><link>https://openai.com/index/update/</link>
            <pubDate>Fri, 16 Oct 2026 12:00:00 GMT</pubDate><description>Release context</description></item>
            </channel></rss>""",
        )
    )
    async with httpx.AsyncClient() as client:
        items = await OfficialBlogCollector(
            "openai_news", "OpenAI News", "https://openai.com/news/rss.xml"
        ).collect(client)
    assert len(items) == 1
    assert items[0].source_slug == "openai_news"
    assert items[0].url == "https://openai.com/index/update/"
    assert items[0].published_at is not None


@pytest.mark.asyncio
@respx.mock
async def test_github_trending_search_covers_bi_and_ai_and_keeps_verified_metadata():
    route = respx.get("https://api.github.com/search/repositories").mock(
        side_effect=[
            httpx.Response(200, json={"items": [{
                "id": 1, "full_name": "data/powerbi-tools", "html_url": "https://github.com/data/powerbi-tools",
                "description": "Power BI semantic model tooling", "pushed_at": "2026-10-16T00:00:00Z",
                "stargazers_count": 123, "forks_count": 8, "language": "Python",
                "license": {"spdx_id": "MIT"}, "topics": ["powerbi", "analytics"],
                "owner": {"login": "data"},
            }]}),
            httpx.Response(200, json={"items": [{
                "id": 2, "full_name": "ai/mcp-agent", "html_url": "https://github.com/ai/mcp-agent",
                "description": "MCP agent examples", "pushed_at": "2026-10-15T00:00:00Z",
                "stargazers_count": 456, "forks_count": 12, "language": "Python",
                "license": None, "topics": ["mcp"], "owner": {"login": "ai"},
            }]}),
        ]
    )
    respx.get(url__regex=r"https://api\.github\.com/repos/.+/releases/latest").mock(
        return_value=httpx.Response(404)
    )

    async with httpx.AsyncClient() as client:
        items = await GitHubCollector().collect(client)

    assert route.call_count == 2
    assert {item.title for item in items} >= {"data/powerbi-tools", "ai/mcp-agent"}
    repo = next(item for item in items if item.title == "data/powerbi-tools")
    assert repo.raw_metadata["license"] == "MIT"
    assert repo.raw_metadata["owner"] == "data"
    assert repo.raw_metadata["topics"] == ["powerbi", "analytics"]


@pytest.mark.asyncio
@respx.mock
async def test_podcast_feed_stores_canonical_episode_url_and_date():
    from app.services.collectors.official_blogs import OfficialBlogCollector

    respx.get("https://podcast.example/feed").mock(
        return_value=httpx.Response(
            200,
            text="""<?xml version="1.0"?><rss version="2.0"><channel><title>Data Show</title>
            <item><title>SQL analytics pipelines</title><link>https://podcast.example/episodes/1</link>
            <guid>episode-1</guid><pubDate>Thu, 15 Oct 2026 12:00:00 GMT</pubDate>
            <description>Data engineering discussion</description></item></channel></rss>""",
            headers={"Content-Type": "application/rss+xml"},
        )
    )

    async with httpx.AsyncClient() as client:
        items = await OfficialBlogCollector("data_podcast", "Data Show", "https://podcast.example/feed").collect(client)

    assert len(items) == 1
    assert items[0].category == "podcast_episode"
    assert items[0].url == "https://podcast.example/episodes/1"
    assert items[0].published_at is not None


@pytest.mark.asyncio
@respx.mock
async def test_external_request_retries_transient_upstream_failure_once():
    route = respx.get("https://example.com/research").mock(
        side_effect=[httpx.Response(503), httpx.Response(200, text="ok")]
    )
    async with httpx.AsyncClient() as client:
        response = await get_with_retry(client, "https://example.com/research", "test", timeout=1)
    assert response.text == "ok"
    assert route.call_count == 2


@pytest.mark.asyncio
@respx.mock
async def test_external_request_follows_feed_redirect():
    respx.get("https://example.com/feed").mock(
        return_value=httpx.Response(301, headers={"Location": "https://feeds.example.com/feed"})
    )
    redirected = respx.get("https://feeds.example.com/feed").mock(
        return_value=httpx.Response(200, text="feed")
    )
    async with httpx.AsyncClient() as client:
        response = await get_with_retry(client, "https://example.com/feed", "test", timeout=1)

    assert response.text == "feed"
    assert redirected.called


def test_html_summary_is_returned_as_readable_text():
    from app.utils.html_text import html_to_text

    assert html_to_text("<p>Power BI&nbsp; updates</p><script>ignored()</script><p>New features</p>") == (
        "Power BI updates New features"
    )

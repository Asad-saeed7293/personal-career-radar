import httpx
import pytest
import respx

from app.services.collectors.arxiv import ArxivCollector
from app.services.collectors.base import CollectorError
from app.services.collectors.github import GitHubCollector
from app.services.collectors.hacker_news import HackerNewsCollector
from app.services.collectors.huggingface import HuggingFaceCollector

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
async def test_arxiv_collector_maps_paper_fields():
    respx.get("http://export.arxiv.org/api/query").mock(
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


@pytest.mark.asyncio
@respx.mock
async def test_arxiv_collector_raises_collector_error_on_timeout():
    respx.get("http://export.arxiv.org/api/query").mock(side_effect=httpx.TimeoutException("timed out"))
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

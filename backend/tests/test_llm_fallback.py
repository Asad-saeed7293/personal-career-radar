import httpx
import pytest
import respx

from app.config import Settings
from app.models.discovery import Discovery
from app.models.mission import Mission
from app.services.llm.base import LLMProviderError
from app.services.llm.null_provider import NullProvider
from app.services.llm.openai_provider import OpenAIProvider
from app.services.llm.provider_factory import (
    generate_with_fallback,
    generate_with_fallback_tracked,
    get_llm_provider,
)

OPENAI_CHAT_URL = "https://api.openai.com/v1/chat/completions"


def _discoveries() -> list[Discovery]:
    return [
        Discovery(
            title="Great RAG Repo",
            summary="A RAG pipeline",
            category="github_repo",
            url="https://example.com/rag",
            relevance_score=90.0,
            score_breakdown={},
            implementation_potential="high",
        ),
        Discovery(
            title="New Model Release",
            summary="A model",
            category="huggingface_model",
            url="https://example.com/model",
            relevance_score=80.0,
            score_breakdown={},
            implementation_potential="medium",
        ),
    ]


def _mission() -> Mission:
    return Mission(
        title="Implement RAG prototype",
        objective="Build a small RAG pipeline",
        use_case="BI document search",
        size="normal",
        difficulty="medium",
        estimated_hours=3.0,
        status="in_progress",
    )


@pytest.mark.asyncio
async def test_null_provider_is_deterministic_and_requires_no_key():
    provider = NullProvider()
    assert provider.is_configured() is True

    first = await provider.generate_briefing(_discoveries())
    second = await provider.generate_briefing(_discoveries())
    assert first == second
    assert first.concept_to_study


def test_factory_returns_null_provider_when_no_api_key():
    settings = Settings(openai_api_key=None)
    provider = get_llm_provider(settings)
    assert isinstance(provider, NullProvider)


def test_factory_returns_openai_provider_when_api_key_set():
    settings = Settings(
        llm_provider="openai",
        openai_api_key="sk-test",
        openai_base_url="https://api.openai.com/v1",
        openai_model="gpt-4o-mini",
    )
    provider = get_llm_provider(settings)
    assert isinstance(provider, OpenAIProvider)


@pytest.mark.asyncio
@respx.mock
async def test_openai_provider_valid_response_is_parsed():
    route = respx.post(OPENAI_CHAT_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": (
                                '{"headline_summary": "Big news", "model_releases": [], '
                                '"repos_to_explore": [], "papers": [], "recommended_resource": null, '
                                '"concept_to_study": "RAG", "mission_suggestion": "Build a RAG demo", '
                                '"estimated_learning_time_minutes": 90, "low_priority_notes": []}'
                            )
                        }
                    }
                ]
            },
        )
    )
    provider = OpenAIProvider(api_key="sk-test", base_url="https://api.openai.com/v1", model="gpt-4o-mini")
    result = await provider.generate_briefing(_discoveries())
    assert result.headline_summary == "Big news"
    assert result.concept_to_study == "RAG"
    assert route.calls.last.request.headers["Authorization"] == "Bearer sk-test"


@pytest.mark.asyncio
@respx.mock
async def test_openai_provider_malformed_json_raises_llm_provider_error():
    respx.post(OPENAI_CHAT_URL).mock(
        return_value=httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]})
    )
    provider = OpenAIProvider(api_key="sk-test", base_url="https://api.openai.com/v1", model="gpt-4o-mini")
    with pytest.raises(LLMProviderError):
        await provider.generate_briefing(_discoveries())


@pytest.mark.asyncio
@respx.mock
async def test_openai_provider_timeout_raises_llm_provider_error():
    respx.post(OPENAI_CHAT_URL).mock(side_effect=httpx.TimeoutException("timed out"))
    provider = OpenAIProvider(api_key="sk-test", base_url="https://api.openai.com/v1", model="gpt-4o-mini")
    with pytest.raises(LLMProviderError):
        await provider.generate_briefing(_discoveries())


@pytest.mark.asyncio
@respx.mock
async def test_generate_with_fallback_falls_back_to_null_on_malformed_json():
    respx.post(OPENAI_CHAT_URL).mock(
        return_value=httpx.Response(200, json={"choices": [{"message": {"content": "not json"}}]})
    )
    provider = OpenAIProvider(api_key="sk-test", base_url="https://api.openai.com/v1", model="gpt-4o-mini")
    result = await generate_with_fallback(provider, "generate_briefing", _discoveries())
    assert result.concept_to_study


@pytest.mark.asyncio
@respx.mock
async def test_generate_with_fallback_falls_back_to_null_on_timeout():
    respx.post(OPENAI_CHAT_URL).mock(side_effect=httpx.TimeoutException("timed out"))
    provider = OpenAIProvider(api_key="sk-test", base_url="https://api.openai.com/v1", model="gpt-4o-mini")
    result = await generate_with_fallback(provider, "generate_recap", _mission())
    assert len(result.review_questions) == 5


@pytest.mark.asyncio
@respx.mock
async def test_generate_with_fallback_tracked_reports_primary_success():
    respx.post(OPENAI_CHAT_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "choices": [
                    {
                        "message": {
                            "content": (
                                '{"headline_summary": "Big news", "model_releases": [], '
                                '"repos_to_explore": [], "papers": [], "recommended_resource": null, '
                                '"concept_to_study": "RAG", "mission_suggestion": "Build a RAG demo", '
                                '"estimated_learning_time_minutes": 90, "low_priority_notes": []}'
                            )
                        }
                    }
                ]
            },
        )
    )
    provider = OpenAIProvider(api_key="sk-test", base_url="https://api.openai.com/v1", model="gpt-4o-mini")
    result, used_primary = await generate_with_fallback_tracked(provider, "generate_briefing", _discoveries())
    assert used_primary is True
    assert result.headline_summary == "Big news"


@pytest.mark.asyncio
@respx.mock
async def test_generate_with_fallback_tracked_reports_fallback_used():
    respx.post(OPENAI_CHAT_URL).mock(side_effect=httpx.TimeoutException("timed out"))
    provider = OpenAIProvider(api_key="sk-test", base_url="https://api.openai.com/v1", model="gpt-4o-mini")
    result, used_primary = await generate_with_fallback_tracked(provider, "generate_briefing", _discoveries())
    assert used_primary is False
    assert result.concept_to_study

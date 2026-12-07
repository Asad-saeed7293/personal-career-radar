import json

import httpx
import pytest
import respx

from app.config import Settings
from app.models.discovery import Discovery
from app.services.llm.base import LLMProviderError
from app.services.llm.gemini_provider import GeminiProvider
from app.services.llm.ollama_provider import OllamaProvider
from app.services.llm.provider_factory import check_provider_health
from app.services.settings_service import SettingsService

GEMINI_GENERATE_CONTENT_URL = (
    "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent"
)
GEMINI_MODEL_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash"
BRIEFING_JSON = {
    "headline_summary": "A sourced update",
    "model_releases": [],
    "repos_to_explore": [],
    "papers": [],
    "recommended_resource": None,
    "concept_to_study": "RAG",
    "mission_suggestion": "Build a small retrieval example",
    "estimated_learning_time_minutes": 60,
    "low_priority_notes": [],
}


def _discovery() -> Discovery:
    return Discovery(
        title="Documented RAG release",
        summary="A source-backed example",
        category="github_repo",
        url="https://github.com/example/rag",
        relevance_score=75,
        score_breakdown={},
        implementation_potential="high",
    )


@pytest.mark.asyncio
@respx.mock
async def test_gemini_uses_official_generate_content_api_and_validates_structured_output():
    route = respx.post(GEMINI_GENERATE_CONTENT_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {"parts": [{"text": json.dumps(BRIEFING_JSON)}]},
                        "finishReason": "STOP",
                    }
                ]
            },
        )
    )
    provider = GeminiProvider(api_key="gemini-secret", model="gemini-2.5-flash")

    result = await provider.generate_briefing([_discovery()])

    assert result.headline_summary == "A sourced update"
    request = route.calls.last.request
    assert request.headers["x-goog-api-key"] == "gemini-secret"
    request_body = json.loads(request.content)
    assert request_body["generationConfig"]["responseMimeType"] == "application/json"
    assert "responseJsonSchema" in request_body["generationConfig"]
    assert request_body["generationConfig"]["thinkingConfig"]["thinkingLevel"] == "low"


@pytest.mark.asyncio
@respx.mock
async def test_gemini_quota_failure_is_clear_and_does_not_include_key():
    respx.post(GEMINI_GENERATE_CONTENT_URL).mock(return_value=httpx.Response(429))
    provider = GeminiProvider(api_key="never-log-this-key", model="gemini-2.5-flash")

    with pytest.raises(LLMProviderError, match="free-tier quota") as error:
        await provider.generate_briefing([_discovery()])
    assert "never-log-this-key" not in str(error.value)


@pytest.mark.asyncio
@respx.mock
async def test_gemini_health_checks_selected_model_without_generation():
    route = respx.get(GEMINI_MODEL_URL).mock(
        return_value=httpx.Response(
            200,
            json={
                "name": "models/gemini-2.5-flash",
                "supportedGenerationMethods": ["generateContent", "countTokens"],
            },
        )
    )
    result = await check_provider_health(
        Settings(gemini_api_key="gemini-test"),
        {"provider": "gemini", "model": "gemini-2.5-flash"},
    )

    assert result["healthy"] is True
    assert route.calls.last.request.headers["x-goog-api-key"] == "gemini-test"


@pytest.mark.asyncio
@respx.mock
async def test_gemini_health_rejects_models_without_generation_support():
    respx.get(GEMINI_MODEL_URL).mock(
        return_value=httpx.Response(
            200,
            json={"name": "models/gemini-2.5-flash", "supportedGenerationMethods": ["countTokens"]},
        )
    )

    result = await check_provider_health(
        Settings(gemini_api_key="gemini-test"),
        {"provider": "gemini", "model": "gemini-2.5-flash"},
    )

    assert result["healthy"] is False
    assert "does not support generateContent" in str(result["message"])


def test_gemini_default_model_is_current_free_tier_model():
    assert Settings(_env_file=None).gemini_model == "gemini-3.8-flash"


@pytest.mark.asyncio
@respx.mock
async def test_ollama_reports_missing_model_without_downloading_it():
    respx.get("http://localhost:11434/api/tags").mock(return_value=httpx.Response(200, json={"models": []}))
    result = await check_provider_health(
        Settings(ollama_base_url="http://localhost:11434"),
        {"provider": "ollama", "model": "llama3.2", "endpoint": "http://localhost:11434"},
    )

    assert result["healthy"] is False
    assert "ollama pull llama3.2" in str(result["message"])


def test_ollama_endpoint_rejects_non_loopback_hosts():
    with pytest.raises(ValueError, match="localhost or a loopback"):
        OllamaProvider(base_url="http://example.com:11434", model="llama3.2")


def test_settings_service_persists_provider_preferences_without_api_keys(db_session, monkeypatch):
    from app.schemas.settings_schemas import SettingsUpdate

    monkeypatch.setattr(
        "app.services.settings_service.get_settings",
        lambda: Settings(gemini_api_key=None, openai_api_key=None),
    )
    service = SettingsService(db_session)
    saved = service.update_settings(
        SettingsUpdate(provider="gemini", model="gemini-2.5-flash")
    )

    assert saved.provider == "gemini"
    assert saved.model == "gemini-2.5-flash"
    assert saved.key_configured is False
    assert "api_key" not in saved.model_dump()
    assert "secret" not in str(saved.model_dump()).lower()


def test_settings_rejects_remote_ollama_endpoint():
    from app.schemas.settings_schemas import SettingsUpdate

    with pytest.raises(ValueError, match="must use HTTPS"):
        SettingsUpdate.model_validate({"provider": "ollama", "endpoint": "http://10.0.0.2:11434"})


def test_settings_rejects_private_https_provider_endpoint():
    from app.schemas.settings_schemas import SettingsUpdate

    with pytest.raises(ValueError, match="public host"):
        SettingsUpdate.model_validate({"provider": "openai_compatible", "endpoint": "https://192.168.1.10/v1"})


@pytest.mark.asyncio
async def test_template_provider_health_is_available_without_credentials():
    result = await check_provider_health(Settings(), {"provider": "template"})
    assert result["configured"] is True
    assert result["healthy"] is True
    assert "no external AI service" in str(result["message"])


@pytest.mark.asyncio
@respx.mock
async def test_openai_compatible_health_checks_selected_model_available():
    respx.get("https://api.example.com/v1/models").mock(
        return_value=httpx.Response(200, json={"data": [{"id": "my-model"}, {"id": "other"}]})
    )

    result = await check_provider_health(
        Settings(),
        {
            "provider": "openai_compatible",
            "api_key": "sk-test",
            "endpoint": "https://api.example.com/v1",
            "model": "my-model",
        },
    )

    assert result["healthy"] is True


@pytest.mark.asyncio
@respx.mock
async def test_openai_compatible_health_rejects_unavailable_model():
    respx.get("https://api.example.com/v1/models").mock(
        return_value=httpx.Response(200, json={"data": [{"id": "other-model"}]})
    )

    result = await check_provider_health(
        Settings(),
        {
            "provider": "openai_compatible",
            "api_key": "sk-test",
            "endpoint": "https://api.example.com/v1",
            "model": "my-model",
        },
    )

    assert result["healthy"] is False
    assert "unavailable" in str(result["message"])

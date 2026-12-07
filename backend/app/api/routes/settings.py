import httpx
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.settings import SchedulerRun
from app.schemas.settings_schemas import AIProviderHealthRead, SchedulerRunRead, SettingsRead, SettingsUpdate
from app.models.auth import User
from app.config import get_settings
from app.services.llm.provider_factory import check_provider_health
from app.services.settings_service import SettingsService
from app.api.deps_auth import require_current_user
from app.utils.errors import ApiError

router = APIRouter(dependencies=[Depends(require_current_user)])


@router.get("/settings", response_model=SettingsRead)
def get_app_settings(db: Session = Depends(get_db)) -> SettingsRead:
    return SettingsService(db).get_settings_read()


@router.put("/settings", response_model=SettingsRead)
def update_app_settings(
    payload: SettingsUpdate,
    user: User = Depends(require_current_user),
    db: Session = Depends(get_db),
) -> SettingsRead:
    if (
        user.role != "admin"
        and (
            payload.scheduler_hour is not None
            or payload.scheduler_minute is not None
            or payload.enabled_source_slugs is not None
        )
    ):
        raise ApiError(403, "admin_required", "System schedule and source configuration require administrator access.")
    return SettingsService(db).update_settings(payload)


@router.post("/settings/ai/health", response_model=AIProviderHealthRead)
async def check_ai_provider(db: Session = Depends(get_db)) -> AIProviderHealthRead:
    preferences = SettingsService(db).get_llm_preferences()
    return AIProviderHealthRead.model_validate(await check_provider_health(get_settings(), preferences))


@router.get("/settings/scheduler-runs", response_model=list[SchedulerRunRead])
def list_scheduler_runs(db: Session = Depends(get_db)) -> list[SchedulerRunRead]:
    runs = db.execute(select(SchedulerRun).order_by(SchedulerRun.started_at.desc())).scalars().all()
    return [SchedulerRunRead.model_validate(run) for run in runs]


@router.get("/settings/ai/models")
async def discover_ai_models(db: Session = Depends(get_db)) -> dict:
    preferences = SettingsService(db).get_llm_preferences()
    provider = preferences["provider"]
    model = preferences.get("model", "")
    api_key = preferences.get("api_key")
    settings = get_settings()

    if provider == "template":
        return {"provider": provider, "selected_model": model, "models": []}
    if provider == "ollama":
        endpoint = preferences.get("endpoint") or settings.ollama_base_url
        headers = {}
        path = "/api/tags"
    elif provider == "openai":
        endpoint = preferences.get("endpoint") or settings.openai_base_url
        headers = {"Authorization": f"Bearer {api_key or settings.openai_api_key or ''}"}
        path = "/models"
    elif provider == "openai_compatible":
        endpoint = preferences.get("endpoint", "")
        headers = {"Authorization": f"Bearer {api_key or ''}"}
        path = "/models"
    elif provider == "anthropic":
        endpoint = preferences.get("endpoint") or "https://api.anthropic.com/v1"
        headers = {"x-api-key": api_key or "", "anthropic-version": "2023-06-01"}
        path = "/models?limit=1000"
    elif provider == "gemini":
        if not (api_key or settings.gemini_api_key):
            raise ApiError(400, "provider_not_configured", "Add this account's Gemini API key in AI Provider Settings.")
        endpoint = "https://generativelanguage.googleapis.com/v1beta"
        headers = {"x-goog-api-key": api_key or settings.gemini_api_key or ""}
        path = "/models"
    else:
        raise ApiError(400, "provider_unsupported", "The selected provider is not supported.")

    if provider not in {"ollama"} and not (
        api_key or (provider == "openai" and settings.openai_api_key) or (provider == "gemini" and settings.gemini_api_key)
    ):
        raise ApiError(400, "provider_not_configured", "Add this account's provider API key in AI Provider Settings.")
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            response = await client.get(f"{endpoint.rstrip('/')}{path}", headers=headers)
            response.raise_for_status()
            payload = response.json()
    except httpx.TimeoutException as exc:
        raise ApiError(504, "provider_timeout", f"{provider} model discovery timed out.") from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status == 429:
            message = f"{provider} rate limit or quota reached (HTTP 429)."
        elif status in {401, 403}:
            message = f"{provider} rejected the API key (HTTP {status})."
        else:
            message = f"{provider} model discovery failed (HTTP {status})."
        raise ApiError(status if status < 500 else 502, "provider_models_failed", message) from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise ApiError(502, "provider_unavailable", f"Could not retrieve models from {provider}.") from exc

    if not isinstance(payload, dict):
        raise ApiError(502, "provider_models_malformed", f"{provider} returned an invalid model response.")

    if provider == "ollama":
        entries = payload.get("models", [])
        if not isinstance(entries, list):
            raise ApiError(502, "provider_models_malformed", "Ollama returned an invalid model list.")
        model_ids = [entry.get("name") for entry in entries if isinstance(entry, dict) and isinstance(entry.get("name"), str)]
    elif provider == "gemini":
        entries = payload.get("models", [])
        if not isinstance(entries, list):
            raise ApiError(502, "provider_models_malformed", "Gemini returned an invalid model list.")
        model_ids = [
            entry["name"].removeprefix("models/")
            for entry in entries
            if isinstance(entry, dict)
            and isinstance(entry.get("supportedGenerationMethods", []), list)
            and "generateContent" in entry.get("supportedGenerationMethods", [])
            and isinstance(entry.get("name"), str)
        ]
    else:
        entries = payload.get("data", [])
        if not isinstance(entries, list):
            raise ApiError(502, "provider_models_malformed", f"{provider} returned an invalid model list.")
        model_ids = [entry.get("id") for entry in entries if isinstance(entry, dict) and isinstance(entry.get("id"), str)]
    return {"provider": provider, "selected_model": model, "models": sorted(set(model_ids))}

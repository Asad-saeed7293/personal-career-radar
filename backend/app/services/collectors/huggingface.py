from __future__ import annotations

from datetime import datetime

import httpx

from app.services.collectors.base import CollectorError, RawDiscovery, get_with_retry

_MODELS_URL = "https://huggingface.co/api/models"


class HuggingFaceCollector:
    slug = "huggingface"

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        try:
            response = await get_with_retry(
                client,
                _MODELS_URL,
                self.slug,
                params={"sort": "createdAt", "direction": -1, "limit": 30},
                timeout=15.0,
            )
            models = response.json()
            if not isinstance(models, list):
                raise CollectorError(self.slug, "models response was not a list")
            items: list[RawDiscovery] = []
            for model in models:
                if not isinstance(model, dict):
                    continue
                model_id = model.get("id") or model.get("modelId")
                if not model_id:
                    continue
                published_at = None
                if model.get("createdAt"):
                    published_at = datetime.fromisoformat(model["createdAt"].replace("Z", "+00:00"))
                items.append(
                    RawDiscovery(
                        external_id=model_id,
                        title=model_id,
                        url=f"https://huggingface.co/{model_id}",
                        source_slug=self.slug,
                        category="huggingface_model",
                        published_at=published_at,
                        summary=model.get("pipeline_tag", "") or "",
                        metrics={"likes": model.get("likes", 0), "downloads": model.get("downloads", 0)},
                        raw_metadata=model,
                    )
                )
            return items
        except CollectorError:
            raise
        except (ValueError, TypeError, KeyError) as exc:
            raise CollectorError(self.slug, "upstream returned malformed model data") from exc

from __future__ import annotations

from datetime import datetime

import httpx

from app.services.collectors.base import CollectorError, RawDiscovery

_MODELS_URL = "https://huggingface.co/api/models"


class HuggingFaceCollector:
    slug = "huggingface"

    async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]:
        try:
            response = await client.get(
                _MODELS_URL,
                params={"sort": "createdAt", "direction": -1, "limit": 30},
                timeout=15.0,
            )
            response.raise_for_status()
        except httpx.HTTPError as exc:
            raise CollectorError(self.slug, str(exc)) from exc

        items: list[RawDiscovery] = []
        for model in response.json():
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

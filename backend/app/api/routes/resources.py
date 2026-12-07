from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.discovery import Discovery
from app.schemas.discovery_schemas import DiscoveryRead

from app.api.deps_auth import require_current_user


router = APIRouter(dependencies=[Depends(require_current_user)])

_RESOURCE_CATEGORIES = ["research_paper", "huggingface_model", "hacker_news"]


@router.get("/resources", response_model=list[DiscoveryRead])
def list_resources(db: Session = Depends(get_db)) -> list[DiscoveryRead]:
    resources = (
        db.execute(
            select(Discovery)
            .where(Discovery.category.in_(_RESOURCE_CATEGORIES))
            .order_by(Discovery.relevance_score.desc())
            .limit(20)
        )
        .scalars()
        .all()
    )
    return [DiscoveryRead.model_validate(resource) for resource in resources]

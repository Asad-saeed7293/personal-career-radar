from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker, with_loader_criteria

from app.config import get_settings

settings = get_settings()

_connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, connect_args=_connect_args)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


@event.listens_for(Session, "do_orm_execute")
def _scope_owned_queries(execute_state) -> None:
    user_id = execute_state.session.info.get("user_id")
    if user_id is None or not execute_state.is_select:
        return
    from app.models.auth import OwnedRecord, UserDiscoveryState

    execute_state.statement = execute_state.statement.options(
        with_loader_criteria(
            OwnedRecord,
            lambda entity: entity.owner_id == user_id,
            include_aliases=True,
        ),
        with_loader_criteria(
            UserDiscoveryState,
            lambda entity: entity.user_id == user_id,
            include_aliases=True,
        ),
    )


@event.listens_for(Session, "before_flush")
def _assign_record_owner(session: Session, _flush_context, _instances) -> None:
    user_id = session.info.get("user_id")
    if user_id is None:
        return
    from app.models.auth import OwnedRecord

    for instance in session.new:
        if isinstance(instance, OwnedRecord) and not getattr(instance, "owner_id", None):
            instance.owner_id = user_id


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_models_import() -> None:
    """Import every model module so Base.metadata is fully populated.

    Deferred (function-local) import: models import Base from this module,
    so importing them at module level here would be circular.
    """
    from app.models import auth, briefing, discovery, mission, project, settings, skill  # noqa: F401

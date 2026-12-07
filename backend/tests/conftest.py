import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db, init_models_import
from app.main import create_app
from app.models.auth import User
from app.utils.timezone import now_utc


@pytest.fixture
def client() -> TestClient:
    return TestClient(create_app())


@pytest.fixture
def db_session():
    init_models_import()
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    testing_session_local = sessionmaker(bind=engine)
    session = testing_session_local()
    session.add(
        User(
            id=1,
            email="test-admin@example.com",
            display_name="Test Administrator",
            role="admin",
            password_hash=None,
            is_active=True,
            setup_pending=False,
            created_at=now_utc(),
        )
    )
    session.commit()
    session.info["user_id"] = 1
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def override_test_admin(app, db_session, user_id: int = 1) -> None:
    from app.api.deps_auth import require_current_user

    def current_user():
        db_session.info["user_id"] = user_id
        return db_session.get(User, user_id)

    app.dependency_overrides[get_db] = lambda: db_session
    app.dependency_overrides[require_current_user] = current_user

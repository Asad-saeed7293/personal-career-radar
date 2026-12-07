from datetime import timedelta

from argon2 import PasswordHasher
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.config import Settings
from app.database import get_db
from app.main import create_app
from app.models.auth import User, UserSetting
from app.models.mission import Mission
from app.models.skill import Skill, SkillAssessment
from app.schemas.settings_schemas import SettingsUpdate
from app.services.settings_service import SettingsService
from app.utils.timezone import now_utc
from tests.conftest import override_test_admin


def test_first_run_admin_setup_requires_configured_token_and_completes_once(db_session, monkeypatch):
    from app.api.routes import auth as auth_route
    from app.services import auth_service

    pending_admin = db_session.get(User, 1)
    pending_admin.password_hash = None
    pending_admin.setup_pending = True
    db_session.commit()

    setup_token = "test-only-setup-token-with-more-than-32-characters"
    test_settings = Settings(_env_file=None, admin_setup_token=setup_token)
    monkeypatch.setattr(auth_route, "get_settings", lambda: test_settings)
    monkeypatch.setattr(auth_service, "get_settings", lambda: test_settings)

    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    client = TestClient(app)
    assert client.get("/api/auth/setup-status").json() == {"setup_required": True}

    payload = {
        "setup_token": "x" * len(setup_token),
        "email": "first-admin@example.com",
        "display_name": "First Admin",
        "password": "A safe temporary passphrase",
    }
    assert client.post("/api/auth/setup", json=payload).status_code == 403

    payload["setup_token"] = setup_token
    setup = client.post("/api/auth/setup", json=payload)
    assert setup.status_code == 200
    assert setup.json()["user"]["email"] == "first-admin@example.com"
    assert "career_session" in client.cookies
    assert client.get("/api/auth/me").status_code == 200
    assert client.get("/api/auth/setup-status").json() == {"setup_required": False}
    assert client.post("/api/auth/setup", json=payload).status_code == 409


def test_protected_api_rejects_anonymous_requests(db_session):
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session

    response = TestClient(app).get("/api/settings")

    assert response.status_code == 401


def test_admin_can_create_account_and_issue_single_use_password_setup(db_session):
    app = create_app()
    override_test_admin(app, db_session)
    client = TestClient(app)

    created = client.post(
        "/api/admin/users",
        json={"email": "new-user@example.com", "display_name": "New User", "role": "user"},
    )
    assert created.status_code == 200
    body = created.json()
    assert body["user"]["email"] == "new-user@example.com"
    assert body["reset_token"]
    assert "password_hash" not in str(body)

    reset = client.post(
        "/api/auth/password-reset",
        json={"token": body["reset_token"], "new_password": "a sufficiently long passphrase"},
    )
    assert reset.status_code == 200
    created_user = db_session.scalar(select(User).where(User.email == "new-user@example.com"))
    assert created_user.password_hash

    reused = client.post(
        "/api/auth/password-reset",
        json={"token": body["reset_token"], "new_password": "another sufficiently long passphrase"},
    )
    assert reused.status_code == 400


def test_admin_routes_require_admin_and_prevent_self_lockout(db_session):
    regular_user = User(
        email="regular@example.com",
        display_name="Regular User",
        role="user",
        password_hash=None,
        is_active=True,
        setup_pending=False,
        created_at=now_utc(),
    )
    db_session.add(regular_user)
    db_session.commit()
    app = create_app()
    override_test_admin(app, db_session, user_id=regular_user.id)

    forbidden = TestClient(app).get("/api/admin/overview")
    assert forbidden.status_code == 403

    override_test_admin(app, db_session)
    cannot_demote = TestClient(app).patch("/api/admin/users/1", json={"role": "user"})
    assert cannot_demote.status_code == 400


def test_admin_role_changes_and_disabling_revoke_existing_user_sessions(db_session):
    password = "correct horse battery staple"
    admin = db_session.get(User, 1)
    admin.password_hash = PasswordHasher().hash(password)
    user = User(
        email="member@example.com",
        display_name="Member",
        role="user",
        password_hash=PasswordHasher().hash(password),
        is_active=True,
        setup_pending=False,
        created_at=now_utc(),
    )
    db_session.add(user)
    db_session.commit()

    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    admin_client = TestClient(app)
    user_client = TestClient(app)
    assert admin_client.post("/api/auth/login", json={"email": admin.email, "password": password}).status_code == 200
    assert user_client.post("/api/auth/login", json={"email": user.email, "password": password}).status_code == 200
    csrf_token = admin_client.get("/api/auth/me").json()["csrf_token"]
    headers = {"X-CSRF-Token": csrf_token}

    assert user_client.get("/api/admin/overview").status_code == 403
    promoted = admin_client.patch(f"/api/admin/users/{user.id}", json={"role": "admin"}, headers=headers)
    assert promoted.status_code == 200
    assert user_client.get("/api/admin/overview").status_code == 200

    demoted = admin_client.patch(f"/api/admin/users/{user.id}", json={"role": "user"}, headers=headers)
    assert demoted.status_code == 200
    assert user_client.get("/api/admin/overview").status_code == 403

    disabled = admin_client.patch(f"/api/admin/users/{user.id}", json={"is_active": False}, headers=headers)
    assert disabled.status_code == 200
    assert user_client.get("/api/auth/me").status_code == 401

    enabled = admin_client.patch(f"/api/admin/users/{user.id}", json={"is_active": True}, headers=headers)
    assert enabled.status_code == 200
    assert user_client.get("/api/auth/me").status_code == 401
    assert user_client.post("/api/auth/login", json={"email": user.email, "password": password}).status_code == 200


def test_login_session_me_and_csrf_protected_logout(db_session):
    user = db_session.get(User, 1)
    user.password_hash = PasswordHasher().hash("correct horse battery staple")
    db_session.commit()
    app = create_app()
    app.dependency_overrides[get_db] = lambda: db_session
    client = TestClient(app)

    login = client.post(
        "/api/auth/login",
        json={"email": user.email, "password": "correct horse battery staple"},
    )
    assert login.status_code == 200
    assert "career_session" in client.cookies
    session = client.get("/api/auth/me").json()
    csrf_token = session["csrf_token"]
    assert session["user"]["email"] == user.email
    assert client.get("/api/auth/me").json()["csrf_token"] == csrf_token

    rejected = client.post("/api/auth/logout")
    assert rejected.status_code == 403
    logged_out = client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_token})
    assert logged_out.status_code == 200
    assert client.get("/api/auth/me").status_code == 401


def test_owned_missions_are_isolated_between_accounts(db_session):
    second_user = User(
        email="second@example.com",
        display_name="Second User",
        role="user",
        password_hash=None,
        is_active=True,
        setup_pending=False,
        created_at=now_utc(),
    )
    db_session.add(second_user)
    db_session.flush()
    second_user_id = second_user.id
    db_session.add(
        Mission(
            owner_id=1,
            title="Admin private task",
            objective="Admin objective",
            use_case="Admin use",
            size="small",
            difficulty="beginner",
            estimated_hours=1,
            status="inbox",
            created_at=now_utc(),
            deadline_at=now_utc() + timedelta(hours=12),
        )
    )
    db_session.add(
        Mission(
            owner_id=second_user_id,
            title="User private task",
            objective="User objective",
            use_case="User use",
            size="small",
            difficulty="beginner",
            estimated_hours=1,
            status="inbox",
            created_at=now_utc(),
            deadline_at=now_utc() + timedelta(hours=12),
        )
    )
    db_session.commit()

    app = create_app()
    override_test_admin(app, db_session)
    admin_tasks = TestClient(app).get("/api/missions").json()
    assert [task["title"] for task in admin_tasks] == ["Admin private task"]

    override_test_admin(app, db_session, user_id=second_user_id)
    user_tasks = TestClient(app).get("/api/missions").json()
    assert [task["title"] for task in user_tasks] == ["User private task"]


def test_provider_credentials_are_encrypted_and_account_scoped(db_session, monkeypatch):
    from cryptography.fernet import Fernet

    encryption_key = Fernet.generate_key().decode("ascii")
    settings = Settings(_env_file=None, app_encryption_key=encryption_key)
    monkeypatch.setattr("app.utils.secret_vault.get_settings", lambda: settings)
    monkeypatch.setattr("app.services.settings_service.get_settings", lambda: settings)

    user_setting = SettingsService(db_session).update_settings(
        SettingsUpdate(provider="gemini", model="gemini-test", api_key="private-provider-secret")
    )
    stored = db_session.scalar(select(UserSetting).where(UserSetting.user_id == 1))

    assert user_setting.key_configured is True
    assert "private-provider-secret" not in str(stored.encrypted_credentials)
    assert "api_key" not in user_setting.model_dump()

    replaced = SettingsService(db_session).update_settings(
        SettingsUpdate(provider="gemini", model="gemini-test", api_key="replacement-provider-secret")
    )
    assert replaced.account_key_configured is True
    assert "replacement-provider-secret" not in str(stored.encrypted_credentials)
    assert "api_key" not in replaced.model_dump()

    removed = SettingsService(db_session).update_settings(
        SettingsUpdate(provider="gemini", model="gemini-test", remove_api_key=True)
    )
    assert removed.account_key_configured is False

    second_user = User(
        email="provider-user@example.com",
        display_name="Provider User",
        role="user",
        password_hash=None,
        is_active=True,
        setup_pending=False,
        created_at=now_utc(),
    )
    db_session.add(second_user)
    db_session.commit()
    db_session.info["user_id"] = second_user.id
    second_user_settings = SettingsService(db_session).get_settings_read()

    assert second_user_settings.key_configured is False
    assert second_user_settings.account_key_configured is False
    assert second_user_settings.provider == "template"
    assert second_user_settings.model == "deterministic"
    assert "private-provider-secret" not in str(second_user_settings.model_dump())


def test_skills_and_assessments_are_scoped_between_accounts(db_session):
    second_user = User(
        email="progress-user@example.com",
        display_name="Progress User",
        role="user",
        password_hash=None,
        is_active=True,
        setup_pending=False,
        created_at=now_utc(),
    )
    db_session.add(second_user)
    db_session.flush()

    admin_skill = Skill(owner_id=1, name="Admin SQL", category="sql", level="competent", updated_at=now_utc())
    user_skill = Skill(
        owner_id=second_user.id,
        name="User Python",
        category="python",
        level="beginner",
        updated_at=now_utc(),
    )
    db_session.add_all([admin_skill, user_skill])
    db_session.flush()
    db_session.add_all(
        [
            SkillAssessment(
                owner_id=1,
                skill_id=admin_skill.id,
                previous_level="developing",
                new_level="competent",
                reason="Admin evidence",
                created_at=now_utc(),
            ),
            SkillAssessment(
                owner_id=second_user.id,
                skill_id=user_skill.id,
                previous_level="not_assessed",
                new_level="beginner",
                reason="User evidence",
                created_at=now_utc(),
            ),
        ]
    )
    db_session.commit()

    app = create_app()
    override_test_admin(app, db_session)
    admin_client = TestClient(app)
    assert [skill["name"] for skill in admin_client.get("/api/skills").json()] == ["Admin SQL"]
    assert admin_client.get("/api/dashboard/metrics").json()["skills_by_level"] == {"competent": 1}
    db_session.info["user_id"] = 1
    assert [assessment.reason for assessment in db_session.scalars(select(SkillAssessment))] == ["Admin evidence"]

    override_test_admin(app, db_session, user_id=second_user.id)
    user_client = TestClient(app)
    assert [skill["name"] for skill in user_client.get("/api/skills").json()] == ["User Python"]
    assert user_client.get("/api/dashboard/metrics").json()["skills_by_level"] == {"beginner": 1}
    db_session.info["user_id"] = second_user.id
    assert [assessment.reason for assessment in db_session.scalars(select(SkillAssessment))] == ["User evidence"]

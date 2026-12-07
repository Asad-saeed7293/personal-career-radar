import hashlib
import hmac
import secrets

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps_auth import SESSION_COOKIE, require_current_user
from app.config import get_settings
from app.database import get_db
from app.models.auth import AuthSession, User
from app.schemas.auth_schemas import (
    AuthResponse,
    PasswordChangeRequest,
    PasswordResetRequest,
    SetupRequest,
    SetupStatusRead,
    LoginRequest,
)
from app.services import auth_service
from app.utils.errors import ApiError

router = APIRouter()
_CSRF_COOKIE = "career_csrf"


def _set_session_cookies(response: Response, token: str) -> None:
    settings = get_settings()
    response.set_cookie(
        SESSION_COOKIE,
        token,
        httponly=True,
        secure=settings.session_cookie_secure,
        samesite="strict",
        max_age=settings.session_max_age_hours * 3600,
        path="/",
    )


def _clear_session_cookies(response: Response) -> None:
    settings = get_settings()
    response.delete_cookie(SESSION_COOKIE, path="/", secure=settings.session_cookie_secure, httponly=True, samesite="strict")
    response.delete_cookie(_CSRF_COOKIE, path="/", secure=settings.session_cookie_secure, samesite="strict")


def _auth_response(user: User, csrf: str) -> AuthResponse:
    return AuthResponse(user=auth_service.user_read(user), csrf_token=csrf)


@router.get("/auth/setup-status", response_model=SetupStatusRead)
def get_setup_status(db: Session = Depends(get_db)) -> SetupStatusRead:
    return SetupStatusRead(setup_required=auth_service.setup_status(db))


@router.post("/auth/setup", response_model=AuthResponse)
def initial_admin_setup(
    payload: SetupRequest,
    response: Response,
    db: Session = Depends(get_db),
) -> AuthResponse:
    if not auth_service.setup_status(db):
        raise ApiError(409, "setup_unavailable", "Initial admin setup has already been completed.")
    user, token, csrf = auth_service.setup_admin(
        db,
        setup_token=payload.setup_token,
        email=str(payload.email),
        display_name=payload.display_name,
        password=payload.password,
    )
    _set_session_cookies(response, token)
    response.set_cookie(_CSRF_COOKIE, csrf, httponly=False, secure=get_settings().session_cookie_secure, samesite="strict", path="/")
    return _auth_response(user, csrf)


@router.post("/auth/login", response_model=AuthResponse)
def sign_in(payload: LoginRequest, request: Request, response: Response, db: Session = Depends(get_db)) -> AuthResponse:
    remote_identity = request.client.host if request.client else "unknown-client"
    user, token, csrf = auth_service.login(
        db,
        email=str(payload.email),
        password=payload.password,
        remote_identity=remote_identity,
    )
    _set_session_cookies(response, token)
    response.set_cookie(_CSRF_COOKIE, csrf, httponly=False, secure=get_settings().session_cookie_secure, samesite="strict", path="/")
    return _auth_response(user, csrf)


@router.get("/auth/me", response_model=AuthResponse)
def current_account(
    request: Request,
    response: Response,
    user: User = Depends(require_current_user),
    db: Session = Depends(get_db),
) -> AuthResponse:
    auth_session = db.get(AuthSession, db.info["auth_session_id"])
    if auth_session is None:
        raise ApiError(401, "session_expired", "Your session has expired. Sign in again.")
    return _auth_response(user, _csrf_for_session(db, auth_session, request, response))


@router.get("/auth/csrf")
def csrf_token(
    request: Request,
    response: Response,
    user: User = Depends(require_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    auth_session = db.get(AuthSession, db.info["auth_session_id"])
    if auth_session is None:
        raise ApiError(401, "session_expired", "Your session has expired. Sign in again.")
    return {"csrf_token": _csrf_for_session(db, auth_session, request, response)}


@router.post("/auth/logout")
def sign_out(
    response: Response,
    user: User = Depends(require_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    auth_session = db.get(AuthSession, db.info["auth_session_id"])
    if auth_session is not None:
        auth_service.revoke_session(db, auth_session)
    _clear_session_cookies(response)
    return {"status": "signed_out"}


@router.post("/auth/change-password")
def update_password(
    payload: PasswordChangeRequest,
    user: User = Depends(require_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    auth_service.change_password(db, user, payload.current_password, payload.new_password)
    return {"status": "password_changed"}


@router.post("/auth/password-reset")
def reset_password(payload: PasswordResetRequest, db: Session = Depends(get_db)) -> dict[str, str]:
    auth_service.reset_password(db, payload.token, payload.new_password)
    return {"status": "password_reset"}


def _csrf_for_session(db: Session, auth_session: AuthSession, request: Request, response: Response) -> str:
    token = request.cookies.get(_CSRF_COOKIE)
    if token and hmac.compare_digest(hashlib.sha256(token.encode("utf-8")).hexdigest(), auth_session.csrf_hash):
        return token

    token = secrets.token_urlsafe(32)
    auth_session.csrf_hash = hashlib.sha256(token.encode("utf-8")).hexdigest()
    settings = get_settings()
    response.set_cookie(
        _CSRF_COOKIE,
        token,
        httponly=False,
        secure=settings.session_cookie_secure,
        samesite="strict",
        path="/",
    )
    db.commit()
    return token

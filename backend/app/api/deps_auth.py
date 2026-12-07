from __future__ import annotations

import hashlib
import hmac
from datetime import timezone

from fastapi import Depends, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.auth import AuthSession, User
from app.utils.errors import ApiError
from app.utils.timezone import now_utc

SESSION_COOKIE = "career_session"


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _as_utc(value):
    return value.replace(tzinfo=timezone.utc) if value.tzinfo is None else value


def require_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    raw_token = request.cookies.get(SESSION_COOKIE)
    if not raw_token:
        raise ApiError(401, "authentication_required", "Sign in to continue.")
    auth_session = db.scalar(
        select(AuthSession).where(
            AuthSession.token_hash == _digest(raw_token),
            AuthSession.revoked_at.is_(None),
        )
    )
    if auth_session is None or _as_utc(auth_session.expires_at) <= now_utc():
        raise ApiError(401, "session_expired", "Your session has expired. Sign in again.")
    user = db.get(User, auth_session.user_id)
    if user is None or not user.is_active or user.setup_pending:
        raise ApiError(401, "account_unavailable", "This account is unavailable.")

    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        origin = request.headers.get("origin")
        if origin and origin.rstrip("/") not in {item.rstrip("/") for item in get_settings().cors_origins}:
            raise ApiError(403, "csrf_failed", "The request origin is not allowed.")
        csrf = request.headers.get("x-csrf-token", "")
        if not csrf or not hmac.compare_digest(_digest(csrf), auth_session.csrf_hash):
            raise ApiError(403, "csrf_failed", "The security token is missing or invalid. Refresh and retry.")

    db.info["user_id"] = user.id
    db.info["auth_session_id"] = auth_session.id
    db.info["csrf_hash"] = auth_session.csrf_hash
    return user


def require_admin(user: User = Depends(require_current_user)) -> User:
    if user.role != "admin":
        raise ApiError(403, "admin_required", "Administrator access is required.")
    return user

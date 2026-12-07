from __future__ import annotations

import hashlib
import hmac
import secrets
from datetime import timedelta

from argon2 import PasswordHasher, exceptions as argon2_errors
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.models.auth import AuthSession, LoginAttempt, PasswordResetToken, User, UserActivity
from app.utils.errors import ApiError
from app.utils.timezone import now_utc

_PASSWORDS = PasswordHasher()
_DUMMY_HASH = _PASSWORDS.hash(secrets.token_urlsafe(32))
_SESSION_COOKIE = "career_session"
_SESSION_HOURS = 24
_RESET_MINUTES = 20
_ATTEMPT_WINDOW = timedelta(minutes=15)
_BLOCK_DURATION = timedelta(minutes=15)
_MAX_ATTEMPTS = 5


def _digest(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


def _normalise_email(email: str) -> str:
    return email.strip().casefold()


def user_read(user: User) -> dict:
    return {"id": user.id, "email": user.email, "display_name": user.display_name, "role": user.role}


def admin_user_read(user: User) -> dict:
    return {
        **user_read(user),
        "is_active": user.is_active,
        "created_at": user.created_at.isoformat(),
        "last_login_at": user.last_login_at.isoformat() if user.last_login_at else None,
    }


def setup_status(db: Session) -> bool:
    return db.scalar(select(func.count()).select_from(User)) == 0 or db.scalar(
        select(func.count()).select_from(User).where(User.setup_pending.is_(True))
    ) > 0


def setup_admin(db: Session, *, setup_token: str, email: str, display_name: str, password: str) -> tuple[User, str, str]:
    configured_token = get_settings().admin_setup_token
    if not configured_token or not hmac.compare_digest(setup_token, configured_token):
        raise ApiError(403, "setup_token_invalid", "The admin setup token is missing or invalid.")
    user = db.scalar(select(User).where(User.setup_pending.is_(True), User.role == "admin").limit(1))
    if user is None:
        raise ApiError(409, "setup_unavailable", "Initial admin setup has already been completed.")
    user.email = _normalise_email(email)
    user.display_name = display_name.strip()
    user.password_hash = _PASSWORDS.hash(password)
    user.setup_pending = False
    user.is_active = True
    db.commit()
    return _create_session(db, user)


def _attempt_key(identity: str) -> str:
    return _digest(identity.casefold())


def login(db: Session, *, email: str, password: str, remote_identity: str) -> tuple[User, str, str]:
    identity_hash = _attempt_key(remote_identity + "\0" + _normalise_email(email))
    attempt = db.get(LoginAttempt, identity_hash)
    now = now_utc()
    if attempt and attempt.blocked_until and _utc(attempt.blocked_until) > now:
        raise ApiError(429, "login_rate_limited", "Too many failed sign-in attempts. Try again later.")
    if attempt and now - _utc(attempt.window_started_at) > _ATTEMPT_WINDOW:
        attempt.failures = 0
        attempt.window_started_at = now
        attempt.blocked_until = None

    user = db.scalar(select(User).where(User.email == _normalise_email(email)))
    password_hash = user.password_hash if user and user.password_hash else _DUMMY_HASH
    try:
        valid_password = _PASSWORDS.verify(password_hash, password)
    except (argon2_errors.VerificationError, argon2_errors.InvalidHashError):
        valid_password = False
    if not user or not user.is_active or not user.password_hash or not valid_password:
        if attempt is None:
            attempt = LoginAttempt(identity_hash=identity_hash, failures=0, window_started_at=now)
            db.add(attempt)
        attempt.failures += 1
        if attempt.failures >= _MAX_ATTEMPTS:
            attempt.blocked_until = now + _BLOCK_DURATION
        db.commit()
        raise ApiError(401, "invalid_credentials", "Email or password is incorrect.")

    if _PASSWORDS.check_needs_rehash(user.password_hash):
        user.password_hash = _PASSWORDS.hash(password)
    if attempt:
        db.delete(attempt)
    user.last_login_at = now
    db.add(UserActivity(user_id=user.id, action="sign_in", occurred_at=now))
    db.commit()
    return _create_session(db, user)


def _create_session(db: Session, user: User) -> tuple[User, str, str]:
    settings = get_settings()
    raw_token = secrets.token_urlsafe(48)
    raw_csrf = secrets.token_urlsafe(32)
    session = AuthSession(
        user_id=user.id,
        token_hash=_digest(raw_token),
        csrf_hash=_digest(raw_csrf),
        created_at=now_utc(),
        expires_at=now_utc() + timedelta(hours=settings.session_max_age_hours or _SESSION_HOURS),
    )
    db.add(session)
    db.commit()
    return user, raw_token, raw_csrf


def revoke_session(db: Session, auth_session: AuthSession) -> None:
    auth_session.revoked_at = now_utc()
    db.add(UserActivity(user_id=auth_session.user_id, action="sign_out", occurred_at=now_utc()))
    db.commit()


def change_password(db: Session, user: User, current_password: str, new_password: str) -> None:
    if not user.password_hash:
        raise ApiError(400, "password_unavailable", "This account needs to complete password setup.")
    try:
        valid = _PASSWORDS.verify(user.password_hash, current_password)
    except (argon2_errors.VerificationError, argon2_errors.InvalidHashError):
        valid = False
    if not valid:
        raise ApiError(400, "current_password_invalid", "The current password is incorrect.")
    user.password_hash = _PASSWORDS.hash(new_password)
    now = now_utc()
    db.query(AuthSession).filter(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)).update(
        {AuthSession.revoked_at: now}, synchronize_session=False
    )
    db.commit()


def create_reset_token(db: Session, user: User) -> str:
    raw_token = secrets.token_urlsafe(48)
    now = now_utc()
    db.query(PasswordResetToken).filter(
        PasswordResetToken.user_id == user.id,
        PasswordResetToken.used_at.is_(None),
    ).update({PasswordResetToken.used_at: now}, synchronize_session=False)
    db.add(
        PasswordResetToken(
            user_id=user.id,
            token_hash=_digest(raw_token),
            created_at=now,
            expires_at=now + timedelta(minutes=_RESET_MINUTES),
        )
    )
    db.query(AuthSession).filter(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)).update(
        {AuthSession.revoked_at: now}, synchronize_session=False
    )
    db.commit()
    return raw_token


def reset_password(db: Session, token: str, password: str) -> None:
    reset = db.scalar(
        select(PasswordResetToken).where(
            PasswordResetToken.token_hash == _digest(token),
            PasswordResetToken.used_at.is_(None),
        )
    )
    if reset is None or _utc(reset.expires_at) <= now_utc():
        raise ApiError(400, "reset_token_invalid", "The password reset link is invalid or expired.")
    user = db.get(User, reset.user_id)
    if user is None or not user.is_active:
        raise ApiError(400, "reset_token_invalid", "The password reset link is invalid or expired.")
    user.password_hash = _PASSWORDS.hash(password)
    user.setup_pending = False
    reset.used_at = now_utc()
    db.commit()


def _utc(value):
    return value.replace(tzinfo=now_utc().tzinfo) if value.tzinfo is None else value

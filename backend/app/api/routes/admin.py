from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps_auth import require_admin
from app.database import get_db
from app.models.auth import AuthSession, User, UserActivity
from app.models.discovery import Source, SourceRun
from app.schemas.auth_schemas import (
    PasswordResetTokenRead,
    UserAdminRead,
    UserCreateRequest,
    UserInvitationRead,
    UserUpdateRequest,
)
from app.services import auth_service
from app.utils.errors import ApiError
from app.utils.timezone import now_utc

router = APIRouter(dependencies=[Depends(require_admin)])


@router.get("/admin/users", response_model=list[UserAdminRead])
def list_users(db: Session = Depends(get_db)) -> list[UserAdminRead]:
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    return [UserAdminRead.model_validate(auth_service.admin_user_read(user)) for user in users]


@router.post("/admin/users", response_model=UserInvitationRead)
def create_user(payload: UserCreateRequest, db: Session = Depends(get_db)) -> UserInvitationRead:
    email = str(payload.email).strip().casefold()
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise ApiError(409, "email_in_use", "An account already exists for this email address.")
    user = User(
        email=email,
        display_name=payload.display_name.strip(),
        role=payload.role,
        password_hash=None,
        is_active=True,
        setup_pending=False,
        created_at=now_utc(),
    )
    db.add(user)
    db.flush()
    token = auth_service.create_reset_token(db, user)
    db.refresh(user)
    return UserInvitationRead(user=auth_service.admin_user_read(user), reset_token=token)


@router.patch("/admin/users/{user_id}", response_model=UserAdminRead)
def update_user(
    user_id: int,
    payload: UserUpdateRequest,
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
) -> UserAdminRead:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "not_found", "User account not found.")
    if user.id == admin.id and payload.is_active is False:
        raise ApiError(400, "cannot_disable_self", "You cannot disable your own active administrator account.")
    if user.id == admin.id and payload.role == "user":
        raise ApiError(400, "cannot_demote_self", "You cannot remove your own administrator access.")
    if (payload.role == "user" or payload.is_active is False) and user.role == "admin" and user.is_active:
        remaining = db.scalar(
            select(func.count()).select_from(User).where(User.role == "admin", User.is_active.is_(True), User.id != user.id)
        )
        if not remaining:
            raise ApiError(400, "last_admin", "At least one active administrator account must remain.")

    if payload.role is not None:
        user.role = payload.role
    if payload.is_active is not None:
        user.is_active = payload.is_active
    if payload.is_active is False:
        db.query(AuthSession).filter(AuthSession.user_id == user.id, AuthSession.revoked_at.is_(None)).update(
            {AuthSession.revoked_at: now_utc()}, synchronize_session=False
        )
    db.commit()
    db.refresh(user)
    return UserAdminRead.model_validate(auth_service.admin_user_read(user))


@router.post("/admin/users/{user_id}/password-reset", response_model=PasswordResetTokenRead)
def issue_password_reset(user_id: int, db: Session = Depends(get_db)) -> PasswordResetTokenRead:
    user = db.get(User, user_id)
    if user is None:
        raise ApiError(404, "not_found", "User account not found.")
    if not user.is_active:
        raise ApiError(400, "account_disabled", "Enable the account before issuing a password reset.")
    return PasswordResetTokenRead(reset_token=auth_service.create_reset_token(db, user))


@router.get("/admin/overview")
def admin_overview(db: Session = Depends(get_db)) -> dict:
    users = db.scalars(select(User).order_by(User.created_at.desc())).all()
    recent_sign_ins = db.execute(
        select(UserActivity, User.email, User.display_name)
        .join(User, User.id == UserActivity.user_id)
        .where(UserActivity.action == "sign_in")
        .order_by(UserActivity.occurred_at.desc())
        .limit(20)
    ).all()
    source_rows = db.execute(
        select(SourceRun, Source.slug)
        .join(Source, Source.id == SourceRun.source_id)
        .order_by(SourceRun.started_at.desc())
        .limit(50)
    ).all()
    latest_sources: dict[str, dict] = {}
    recent_failures: list[dict] = []
    for run, slug in source_rows:
        if slug not in latest_sources:
            latest_sources[slug] = {
                "source": slug,
                "status": run.status,
                "last_run_at": run.started_at.isoformat(),
                "items_new": run.items_new,
            }
        if run.status == "failed" and len(recent_failures) < 10:
            recent_failures.append(
                {
                    "source": slug,
                    "occurred_at": run.started_at.isoformat(),
                    "error": run.error_message,
                }
            )
    return {
        "users": {
            "total": len(users),
            "active": sum(1 for user in users if user.is_active),
            "disabled": sum(1 for user in users if not user.is_active),
        },
        "recent_sign_ins": [
            {
                "email": email,
                "display_name": name,
                "occurred_at": activity.occurred_at.isoformat(),
            }
            for activity, email, name in recent_sign_ins
        ],
        "research_sources": list(latest_sources.values()),
        "recent_source_failures": recent_failures,
        "generated_at": now_utc().isoformat(),
    }

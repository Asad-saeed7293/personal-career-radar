from typing import Literal

from pydantic import BaseModel, EmailStr, Field, model_validator


class AuthUserRead(BaseModel):
    id: int
    email: str
    display_name: str
    role: Literal["admin", "user"]


class AuthResponse(BaseModel):
    user: AuthUserRead
    csrf_token: str


class SetupRequest(BaseModel):
    setup_token: str = Field(min_length=32, max_length=512)
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=128)
    password: str = Field(min_length=12, max_length=256)


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=256)


class SetupStatusRead(BaseModel):
    setup_required: bool


class PasswordChangeRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=256)
    new_password: str = Field(min_length=12, max_length=256)


class PasswordResetRequest(BaseModel):
    token: str = Field(min_length=32, max_length=512)
    new_password: str = Field(min_length=12, max_length=256)


class UserCreateRequest(BaseModel):
    email: EmailStr
    display_name: str = Field(min_length=1, max_length=128)
    role: Literal["admin", "user"] = "user"


class UserUpdateRequest(BaseModel):
    role: Literal["admin", "user"] | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def require_change(self):
        if self.role is None and self.is_active is None:
            raise ValueError("Specify a role or account status change.")
        return self


class UserAdminRead(BaseModel):
    id: int
    email: str
    display_name: str
    role: Literal["admin", "user"]
    is_active: bool
    created_at: str
    last_login_at: str | None


class UserInvitationRead(BaseModel):
    user: UserAdminRead
    reset_token: str


class PasswordResetTokenRead(BaseModel):
    reset_token: str

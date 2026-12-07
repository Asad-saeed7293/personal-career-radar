from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings
from app.utils.errors import ApiError


def encrypt_secret(value: str) -> str:
    key = get_settings().app_encryption_key
    if not key:
        raise ApiError(
            503,
            "encryption_not_configured",
            "Secure credential storage is unavailable. Configure APP_ENCRYPTION_KEY in backend/.env.",
        )
    try:
        return Fernet(key.encode("ascii")).encrypt(value.encode("utf-8")).decode("ascii")
    except (ValueError, TypeError) as exc:
        raise ApiError(503, "encryption_misconfigured", "APP_ENCRYPTION_KEY is invalid.") from exc


def decrypt_secret(value: str) -> str:
    key = get_settings().app_encryption_key
    if not key:
        raise ApiError(
            503,
            "encryption_not_configured",
            "Secure credential storage is unavailable. Configure APP_ENCRYPTION_KEY in backend/.env.",
        )
    try:
        return Fernet(key.encode("ascii")).decrypt(value.encode("ascii")).decode("utf-8")
    except (ValueError, TypeError, InvalidToken) as exc:
        raise ApiError(503, "credential_decryption_failed", "Saved provider credentials cannot be decrypted.") from exc

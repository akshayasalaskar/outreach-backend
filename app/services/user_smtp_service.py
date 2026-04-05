import base64
import hashlib

from bson import ObjectId
from cryptography.fernet import Fernet

from app.core.config import get_settings
from app.db.mongo import db


settings = get_settings()


def _fernet() -> Fernet:
    # If an explicit key is missing, derive one from JWT secret to keep env setup simple.
    if settings.smtp_credentials_encryption_key:
        key_bytes = settings.smtp_credentials_encryption_key.encode("utf-8")
        return Fernet(key_bytes)
    digest = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    derived_key = base64.urlsafe_b64encode(digest)
    return Fernet(derived_key)


def encrypt_secret(raw_secret: str) -> str:
    return _fernet().encrypt(raw_secret.encode("utf-8")).decode("utf-8")


def decrypt_secret(token: str) -> str:
    return _fernet().decrypt(token.encode("utf-8")).decode("utf-8")


async def set_user_smtp_credentials(
    user_id: str,
    smtp_email: str,
    app_password: str,
    *,
    phone: str | None = None,
    linkedin_url: str | None = None,
) -> None:
    encrypted = encrypt_secret(app_password)
    await db.users.update_one(
        {"_id": ObjectId(user_id)},
        {
            "$set": {
                "smtp_email": smtp_email,
                "smtp_app_password_enc": encrypted,
                "smtp_configured": True,
                "phone": phone,
                "linkedin_url": linkedin_url,
            }
        },
    )

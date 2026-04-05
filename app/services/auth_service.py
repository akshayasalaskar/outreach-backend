from datetime import UTC, datetime, timedelta

import jwt
from bson import ObjectId
from fastapi import HTTPException, status
from google.auth.transport import requests
from google.oauth2 import id_token as google_id_token

from app.core.config import get_settings
from app.db.mongo import db


settings = get_settings()


async def verify_google_token(token: str) -> dict:
    try:
        info = google_id_token.verify_oauth2_token(
            token,
            requests.Request(),
            settings.google_client_id,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Google token",
        ) from exc
    return info


async def get_or_create_user(email: str, name: str | None) -> dict:
    user = await db.users.find_one({"email": email})
    if user:
        return user

    new_user = {
        "email": email,
        "name": name,
        "credits": settings.default_user_credits,
        "smtp_configured": False,
        "created_at": datetime.now(UTC),
    }
    result = await db.users.insert_one(new_user)
    new_user["_id"] = result.inserted_id
    return new_user


def create_jwt(payload: dict) -> str:
    exp = datetime.now(UTC) + timedelta(minutes=settings.jwt_expire_minutes)
    full_payload = {**payload, "exp": exp}
    return jwt.encode(full_payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_jwt(token: str) -> dict:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token",
        ) from exc


async def get_user_by_id(user_id: str) -> dict:
    if not ObjectId.is_valid(user_id):
        raise HTTPException(status_code=400, detail="Invalid user id")
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user

from fastapi import APIRouter, Depends
from pydantic import BaseModel, EmailStr

from app.dependencies.auth import current_user_id
from app.schemas.common import TokenOut
from app.schemas.requests import GoogleAuthRequest, UserSmtpConfigRequest
from app.services.auth_service import create_jwt, get_or_create_user, verify_google_token
from app.services.user_smtp_service import set_user_smtp_credentials
from app.utils.serializers import to_jsonable


router = APIRouter(prefix="/auth", tags=["auth"])


class UserSmtpConfigResponse(BaseModel):
    smtp_email: EmailStr
    configured: bool
    phone: str | None = None
    linkedin_url: str | None = None


@router.post("/google", response_model=TokenOut)
async def google_auth(payload: GoogleAuthRequest):
    info = await verify_google_token(payload.id_token)
    email = info.get("email")
    name = info.get("name")
    user = await get_or_create_user(email=email, name=name)
    token = create_jwt({"sub": str(user["_id"]), "email": user["email"]})
    return {"access_token": token, "user": to_jsonable(user)}


@router.post("/smtp-config", response_model=UserSmtpConfigResponse)
async def configure_user_smtp(
    payload: UserSmtpConfigRequest,
    user_id: str = Depends(current_user_id),
):
    await set_user_smtp_credentials(
        user_id=user_id,
        smtp_email=payload.smtp_email,
        app_password=payload.smtp_app_password,
        phone=payload.phone,
        linkedin_url=payload.linkedin_url,
    )
    return {
        "smtp_email": payload.smtp_email,
        "configured": True,
        "phone": payload.phone,
        "linkedin_url": payload.linkedin_url,
    }

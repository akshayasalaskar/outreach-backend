from typing import Optional

from pydantic import BaseModel, EmailStr, field_validator


class GoogleAuthRequest(BaseModel):
    id_token: str


class GenerateEmailRequest(BaseModel):
    resume_id: str
    recipient_email: EmailStr


class SendEmailsRequest(BaseModel):
    resume_id: str
    recipient_emails: list[EmailStr]
    subject: str = "Outreach"


class UserSmtpConfigRequest(BaseModel):
    smtp_email: EmailStr
    smtp_app_password: str
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None

    @field_validator("phone", "linkedin_url", mode="before")
    @classmethod
    def empty_str_to_none(cls, v: object) -> object:
        if isinstance(v, str) and not v.strip():
            return None
        return v

    @field_validator("linkedin_url")
    @classmethod
    def normalize_linkedin(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return None
        s = v.strip()
        if not s:
            return None
        if s.startswith(("http://", "https://")):
            return s
        return f"https://{s}"


class RefineEmailRequest(BaseModel):
    current_content: str
    instructions: str
    recipient_email: EmailStr

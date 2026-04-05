from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field


class UserOut(BaseModel):
    id: str = Field(alias="_id")
    email: EmailStr
    name: Optional[str] = None
    credits: int
    smtp_configured: bool = False
    smtp_email: Optional[EmailStr] = None
    phone: Optional[str] = None
    linkedin_url: Optional[str] = None
    created_at: datetime


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


class ResumeOut(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    file_name: str
    file_url: str | None = None
    summary: str
    created_at: datetime


class LeadsOut(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    emails: list[EmailStr]


class EmailRecordOut(BaseModel):
    id: str = Field(alias="_id")
    user_id: str
    recipient: EmailStr
    content: str
    status: str
    timestamp: datetime

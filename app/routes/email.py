from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Request

from app.core.config import get_settings
from app.db.mongo import db
from app.dependencies.auth import current_user_id
from app.schemas.requests import GenerateEmailRequest, RefineEmailRequest, SendEmailsRequest
from app.services.llm_service import refine_outreach_email
from app.services.queue_service import enqueue_email_job, mark_job_if_new
from app.services.rate_limit_service import enforce_rate_limit
from app.services.workflow_service import generate_email_with_graph


settings = get_settings()
router = APIRouter(tags=["email"])


@router.post("/generate-email")
async def generate_email(
    payload: GenerateEmailRequest,
    request: Request,
    user_id: str = Depends(current_user_id),
):
    await enforce_rate_limit(request, "generate-email")
    if not ObjectId.is_valid(payload.resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume id")
    resume = await db.resumes.find_one({"_id": ObjectId(payload.resume_id)})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    if str(resume["user_id"]) != user_id:
        raise HTTPException(status_code=403, detail="Forbidden")

    content = await generate_email_with_graph(
        resume_summary=resume["summary"],
        recipient_email=payload.recipient_email,
    )
    return {"recipient": payload.recipient_email, "content": content}


@router.post("/refine-email")
async def refine_email(
    payload: RefineEmailRequest,
    request: Request,
    user_id: str = Depends(current_user_id),
):
    await enforce_rate_limit(request, "refine-email")
    instructions = payload.instructions.strip()
    if not instructions:
        raise HTTPException(status_code=400, detail="Instructions cannot be empty")
    body = payload.current_content.strip()
    if not body:
        raise HTTPException(status_code=400, detail="Email content cannot be empty")

    content = await refine_outreach_email(
        current_content=payload.current_content,
        instructions=instructions,
        recipient_email=str(payload.recipient_email),
    )
    return {"recipient": str(payload.recipient_email), "content": content}


@router.post("/send-emails")
async def send_emails(
    payload: SendEmailsRequest,
    request: Request,
    user_id: str = Depends(current_user_id),
):
    await enforce_rate_limit(request, "send-emails")
    if not ObjectId.is_valid(payload.resume_id):
        raise HTTPException(status_code=400, detail="Invalid resume id")
    resume = await db.resumes.find_one({"_id": ObjectId(payload.resume_id)})
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    if str(resume["user_id"]) != user_id:
        raise HTTPException(status_code=403, detail="Forbidden")
    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user or not user.get("smtp_configured"):
        raise HTTPException(status_code=400, detail="Configure SMTP credentials first via /auth/smtp-config")

    # Enqueue jobs; worker handles sending and credit deduction.
    count = 0
    skipped = 0
    for recipient in payload.recipient_emails:
        job = {
            "user_id": user_id,
            "recipient_email": recipient,
            "resume_summary": resume["summary"],
            "subject": payload.subject,
            "credits_per_email": settings.credits_per_email,
        }
        is_new = await mark_job_if_new(
            f"{user_id}:{recipient}:{payload.resume_id}:{payload.subject}"
        )
        if not is_new:
            skipped += 1
            continue
        await enqueue_email_job(job)
        count += 1

    return {"queued": count, "skipped_duplicates": skipped}

import asyncio
import logging

import redis.exceptions
from bson import ObjectId

from app.db.mongo import db
from app.services.credit_service import deduct_credits
from app.services.email_service import append_email_signature, create_email_record, send_email_smtp
from app.services.queue_service import dequeue_email_job
from app.services.user_smtp_service import decrypt_secret
from app.services.workflow_service import generate_email_with_graph

logger = logging.getLogger(__name__)


async def process_job(job: dict) -> None:
    user_id = job["user_id"]
    recipient = job["recipient_email"]
    subject = job.get("subject", "Outreach")
    summary = job["resume_summary"]
    credits_per_email = int(job.get("credits_per_email", 5))

    user = await db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        return
    smtp_email = user.get("smtp_email")
    smtp_secret_encrypted = user.get("smtp_app_password_enc")
    if not smtp_email or not smtp_secret_encrypted:
        await create_email_record(
            user_id=user_id,
            recipient=recipient,
            content="Failed to send: user SMTP credentials not configured",
            status="failed",
        )
        return

    try:
        content = await generate_email_with_graph(summary, recipient)
        smtp_app_password = decrypt_secret(smtp_secret_encrypted)
        sender_name = str(user.get("name") or "").strip()
        plain_body, html_body = append_email_signature(
            content,
            sender_name=sender_name,
            sender_email=smtp_email,
            phone=user.get("phone"),
            linkedin_url=user.get("linkedin_url"),
        )
        send_email_smtp(
            to_email=recipient,
            subject=subject,
            plain_body=plain_body,
            smtp_email=smtp_email,
            smtp_app_password=smtp_app_password,
            html_body=html_body,
        )
        await deduct_credits(user_id, credits_per_email)
        await create_email_record(user_id=user_id, recipient=recipient, content=plain_body, status="sent")
    except Exception as exc:
        await create_email_record(
            user_id=user_id,
            recipient=recipient,
            content=f"Failed to send: {exc}",
            status="failed",
        )


async def run_worker() -> None:
    while True:
        try:
            job = await dequeue_email_job(timeout_seconds=5)
        except (
            redis.exceptions.ConnectionError,
            redis.exceptions.TimeoutError,
            OSError,
        ) as exc:
            logger.warning(
                "Redis is not reachable (%s). Start Redis on REDIS_URL (e.g. docker compose up redis), retrying in 5s…",
                exc,
            )
            await asyncio.sleep(5)
            continue
        if not job:
            await asyncio.sleep(1)
            continue
        await process_job(job)


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(levelname)s %(message)s",
    )
    try:
        asyncio.run(run_worker())
    except KeyboardInterrupt:
        logger.info("Email worker stopped.")

import json
import hashlib
from datetime import UTC, datetime

from app.core.config import get_settings
from app.db.redis_client import redis_client


settings = get_settings()


async def enqueue_email_job(payload: dict) -> None:
    payload["job_id"] = hashlib.sha256(
        f"{payload['user_id']}:{payload['recipient_email']}:{payload['resume_summary']}".encode("utf-8")
    ).hexdigest()
    payload["queued_at"] = datetime.now(UTC).isoformat()
    await redis_client.lpush(settings.redis_queue_key, json.dumps(payload))


async def dequeue_email_job(timeout_seconds: int = 5) -> dict | None:
    item = await redis_client.brpop(settings.redis_queue_key, timeout=timeout_seconds)
    if not item:
        return None
    _, raw = item
    return json.loads(raw)


async def mark_job_if_new(job_id: str) -> bool:
    key = f"jobdedupe:{job_id}"
    was_set = await redis_client.set(key, "1", ex=3600, nx=True)
    return bool(was_set)

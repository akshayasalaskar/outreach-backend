from fastapi import HTTPException, Request

from app.core.config import get_settings
from app.db.redis_client import redis_client


settings = get_settings()


async def enforce_rate_limit(request: Request, key_suffix: str) -> None:
    ip = request.client.host if request.client else "unknown"
    key = f"rate:{ip}:{key_suffix}"
    current = await redis_client.incr(key)
    if current == 1:
        await redis_client.expire(key, settings.rate_limit_window_seconds)
    if current > settings.rate_limit_requests:
        raise HTTPException(status_code=429, detail="Rate limit exceeded")

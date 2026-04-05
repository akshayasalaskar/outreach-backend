import hashlib

from langchain_openai import ChatOpenAI

from app.core.config import get_settings
from app.db.redis_client import redis_client


settings = get_settings()
llm = ChatOpenAI(api_key=settings.openai_api_key, model=settings.openai_model, temperature=0.2)


async def cached_llm_call(prompt: str) -> str:
    digest = hashlib.sha256(prompt.encode("utf-8")).hexdigest()
    cache_key = f"{settings.redis_llm_cache_prefix}:{digest}"
    cached = await redis_client.get(cache_key)
    if cached:
        return cached

    response = await llm.ainvoke(prompt)
    text = response.content if isinstance(response.content, str) else str(response.content)
    await redis_client.set(cache_key, text, ex=3600)
    return text


async def summarize_resume(text: str) -> str:
    prompt = (
        "You are an expert recruiter assistant.\n"
        "Summarize the resume into key strengths, target roles, domain expertise, and top impact bullets.\n\n"
        f"Resume:\n{text}"
    )
    return await cached_llm_call(prompt)


async def generate_outreach_email(summary: str, recipient_email: str) -> str:
    prompt = (
        "Write a concise, personalized cold outreach email.\n"
        "Use the resume summary and tailor it to recipient context.\n"
        "Keep under 200 words with clear CTA.\n\n"
        f"Recipient: {recipient_email}\n"
        f"Resume Summary:\n{summary}"
    )
    return await cached_llm_call(prompt)


async def refine_outreach_email(current_content: str, instructions: str, recipient_email: str) -> str:
    prompt = (
        "You are an expert cold-email editor.\n"
        "Revise the email below according to the user's instructions.\n"
        "Keep it concise unless they ask for more detail.\n"
        "Return only the revised email body—no subject line, quotes, or preamble unless they explicitly ask.\n\n"
        f"Recipient: {recipient_email}\n\n"
        f"User instructions:\n{instructions}\n\n"
        f"Current email:\n{current_content}"
    )
    return await cached_llm_call(prompt)

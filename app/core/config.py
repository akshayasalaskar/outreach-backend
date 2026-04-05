from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Outreach Backend"
    app_env: str = "dev"
    app_debug: bool = True
    api_prefix: str = "/api/v1"

    mongo_uri: str = "mongodb://localhost:27017"
    mongo_db: str = "outreach_db"

    redis_url: str = "redis://localhost:6379/0"
    redis_queue_key: str = "outreach:email_jobs"
    redis_llm_cache_prefix: str = "outreach:llm"

    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"

    google_client_id: str = ""

    jwt_secret: str = "change_me"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7

    smtp_host: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_app_password: str = ""
    smtp_from_email: str = ""
    smtp_credentials_encryption_key: str = ""

    default_user_credits: int = 200
    credits_per_email: int = 5
    rate_limit_requests: int = 30
    rate_limit_window_seconds: int = 60

    # Comma-separated list, e.g. "http://localhost:8080,http://127.0.0.1:8080"
    cors_origins: str = "http://localhost:8080,http://127.0.0.1:8080"

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")


@lru_cache
def get_settings() -> Settings:
    return Settings()

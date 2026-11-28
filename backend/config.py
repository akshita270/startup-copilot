from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    groq_api_key: str
    supabase_url: str
    supabase_service_key: str
    supabase_jwt_secret: str
    frontend_url: str = "http://localhost:5173"

    # New integrations
    tavily_api_key: str = ""
    redis_url: str = "redis://localhost:6379"
    sentry_dsn: str = ""
    langfuse_public_key: str = ""
    langfuse_secret_key: str = ""
    langfuse_host: str = "https://cloud.langfuse.com"
    admin_emails: str = ""  # comma-separated list of admin email addresses

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_secret_key: str = "dev-secret"
    app_base_url: str = "http://localhost:8000"

    database_url: str = "postgresql+psycopg://autoflow:autoflow@db:5432/autoflow"

    redis_url: str = "redis://redis:6379/0"
    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"

    anthropic_api_key: str = ""
    anthropic_model: str = "claude-sonnet-4-6"

    jwt_algorithm: str = "HS256"
    jwt_expires_minutes: int = 1440

    stripe_secret_key: str = Field(default="")


@lru_cache
def get_settings() -> Settings:
    return Settings()

"""Application configuration."""

import json
from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Runtime settings loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "TutorGuard"
    app_env: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/tutorguard"

    cors_allow_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:3000",
            "http://127.0.0.1:3000",
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://localhost:5175",
            "http://127.0.0.1:5175",
        ]
    )
    cors_allow_credentials: bool = False

    llm_provider: str = "openai"

    openai_api_key: str | None = None
    openai_default_model: str = "gpt-5.4"
    openai_timeout_seconds: float = 120.0
    openai_max_retries: int = 2
    openai_retry_backoff_seconds: float = 0.5
    openai_file_search_enabled: bool = True
    openai_file_search_model: str = "gpt-5.4"
    openai_file_search_max_results: int = 3
    openai_file_search_include_results: bool = True
    openai_vector_store_scope: str = "course"
    anthropic_api_key: str | None = None
    anthropic_default_model: str = "claude-opus-4-1-20250805"
    gemini_api_key: str | None = None
    gemini_default_model: str = "gemini-2.5-pro"
    xai_api_key: str | None = None
    xai_default_model: str = "grok-4.20-reasoning"

    @field_validator("cors_allow_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            try:
                parsed = json.loads(value)
            except json.JSONDecodeError:
                parsed = None
            if isinstance(parsed, list):
                return [str(origin).strip() for origin in parsed if str(origin).strip()]
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @field_validator("openai_vector_store_scope")
    @classmethod
    def validate_openai_vector_store_scope(cls, value: str) -> str:
        normalized = value.strip().lower()
        if normalized not in {"course", "assignment"}:
            raise ValueError("OPENAI_VECTOR_STORE_SCOPE must be course or assignment")
        return normalized

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


@lru_cache
def get_settings() -> Settings:
    return Settings()

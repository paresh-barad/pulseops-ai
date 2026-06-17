"""Application configuration via environment variables."""

from functools import lru_cache
from typing import Annotated, Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict


class Settings(BaseSettings):
    """12-factor configuration loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Application
    app_name: str = Field(default="PulseOps AI", alias="APP_NAME")
    app_env: Literal["development", "staging", "production"] = Field(
        default="development", alias="APP_ENV"
    )
    debug: bool = Field(default=False, alias="DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")

    # API
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_key: str | None = Field(default=None, alias="API_KEY")

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://pulseops:pulseops_secret@localhost:5432/pulseops",
        alias="DATABASE_URL",
    )

    # CORS
    cors_origins: Annotated[list[str], NoDecode] = Field(
        default=["http://localhost:5173", "http://127.0.0.1:5173"],
        alias="CORS_ORIGINS",
    )

    # AI Provider
    ai_enabled: bool = Field(default=True, alias="AI_ENABLED")
    ai_provider_base_url: str | None = Field(default=None, alias="AI_PROVIDER_BASE_URL")
    ai_provider_api_key: str | None = Field(default=None, alias="AI_PROVIDER_API_KEY")
    ai_model: str = Field(default="gpt-4o-mini", alias="AI_MODEL")
    ai_max_tokens: int = Field(default=2048, alias="AI_MAX_TOKENS")
    ai_timeout_seconds: int = Field(default=60, alias="AI_TIMEOUT_SECONDS")

    # Detection
    detection_error_multiplier: float = Field(default=3.0, alias="DETECTION_ERROR_MULTIPLIER")
    detection_min_error_count: int = Field(default=5, alias="DETECTION_MIN_ERROR_COUNT")
    detection_volume_multiplier: float = Field(default=2.5, alias="DETECTION_VOLUME_MULTIPLIER")
    anomaly_score_threshold: float = Field(default=70.0, alias="ANOMALY_SCORE_THRESHOLD")
    workflow_auto_trigger: bool = Field(default=True, alias="WORKFLOW_AUTO_TRIGGER")
    ai_auto_analyze: bool = Field(default=True, alias="AI_AUTO_ANALYZE")

    # Webhooks
    webhook_simulation_mode: bool = Field(default=True, alias="WEBHOOK_SIMULATION_MODE")
    webhook_timeout_seconds: int = Field(default=30, alias="WEBHOOK_TIMEOUT_SECONDS")
    webhook_default_endpoint_url: str | None = Field(
        default="https://hooks.example.com/pulseops",
        alias="WEBHOOK_DEFAULT_ENDPOINT_URL",
    )

    # Metrics engine
    metrics_cache_ttl_seconds: int = Field(default=30, alias="METRICS_CACHE_TTL_SECONDS")
    metrics_default_window_minutes: int = Field(default=5, alias="METRICS_DEFAULT_WINDOW_MINUTES")

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()

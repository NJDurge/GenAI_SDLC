"""
settings.py
-----------
All application configuration lives here.
Values are loaded from environment variables (or .env file).

Why pydantic-settings?
  - Validates config types automatically (e.g., int, bool)
  - Raises clear errors if required values are missing
  - Single source of truth for all settings
"""

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field
from typing import List


class Settings(BaseSettings):
    """
    Application settings loaded from environment variables.

    Required variables must be set in .env (see .env.example).
    Optional variables have sensible defaults.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,  # DIAL_API_KEY == dial_api_key
        extra="ignore",        # Ignore unknown env vars
    )

    # ── App ──────────────────────────────────────────────────
    app_name: str = "Multi-Agent SDLC Platform"
    app_version: str = "0.1.0"
    app_env: str = Field(default="development")
    app_host: str = Field(default="0.0.0.0")
    app_port: int = Field(default=8000)
    debug: bool = Field(default=False)

    # ── EPAM DIAL (LLM Provider) ─────────────────────────────
    # DIAL is OpenAI-compatible, so we use the OpenAI client
    # pointed at the DIAL base URL.
    dial_api_key: str = Field(..., description="EPAM DIAL API Key")
    dial_api_base: str = Field(..., description="EPAM DIAL API Base URL (e.g. https://ai-proxy.lab.epam.com/openai)")
    dial_model_name: str = Field(default="gpt-4o")
    dial_api_version: str = Field(default="2024-02-01", description="Azure OpenAI API version used by DIAL")
    dial_timeout: int = Field(default=120)
    dial_max_retries: int = Field(default=3)

    # ── PostgreSQL ───────────────────────────────────────────
    database_url: str = Field(..., description="Async PostgreSQL connection URL")
    database_pool_size: int = Field(default=10)
    database_max_overflow: int = Field(default=20)
    database_echo: bool = Field(default=False)  # True = log every SQL query

    # ── Redis ────────────────────────────────────────────────
    redis_url: str = Field(..., description="Redis connection URL")
    redis_cache_ttl: int = Field(default=3600)  # 1 hour

    # ── LangSmith Tracing ────────────────────────────────────
    langchain_api_key: str = Field(default="")
    langchain_tracing_v2: bool = Field(default=False)
    langchain_project: str = Field(default="multi-agent-sdlc")

    # ── Logging ──────────────────────────────────────────────
    log_level: str = Field(default="INFO")

    # ── CORS ─────────────────────────────────────────────────
    cors_origins: List[str] = Field(default=["*"])

    # ── Rate Limiting ────────────────────────────────────────
    rate_limit_per_minute: int = Field(default=60)

    # ── Computed helpers ─────────────────────────────────────
    @property
    def is_production(self) -> bool:
        return self.app_env == "production"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"


# Single shared instance — import this everywhere:
#   from app.config.settings import settings
settings = Settings()

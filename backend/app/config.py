from functools import lru_cache
from typing import Literal

from pydantic import Field, PostgresDsn, RedisDsn, computed_field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", case_sensitive=False)

    # App
    app_name: str = "AI Governance Copilot"
    app_version: str = "0.1.0"
    environment: Literal["development", "staging", "production"] = "development"
    debug: bool = False
    log_level: str = "INFO"

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    workers: int = 1

    # Database
    database_url: PostgresDsn = Field(..., description="Async PostgreSQL URL (postgresql+asyncpg://...)")
    db_pool_size: int = 10
    db_max_overflow: int = 20
    db_pool_timeout: int = 30
    db_echo: bool = False

    # Redis
    redis_url: RedisDsn = Field(default="redis://localhost:6379/0")

    # Auth
    jwt_secret_key: str = Field(..., min_length=32)
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 15
    jwt_refresh_token_expire_days: int = 7

    # OpenAI
    openai_api_key: str = Field(..., description="OpenAI API key")
    openai_model: str = "gpt-4o"
    openai_max_tokens_per_scan: int = 4096
    openai_timeout_seconds: int = 60

    # Scan backend — which AI integration to use for LLM-based scanning
    # "agents_sdk"   → OpenAI Agents SDK (Agent + Runner, existing implementation)
    # "responses_api" → OpenAI Responses API (function calling + structured outputs)
    scan_backend: Literal["agents_sdk", "responses_api"] = "responses_api"

    # Responses API circuit breaker
    responses_cb_failure_threshold: int = 5
    responses_cb_reset_timeout_s: float = 60.0

    # OTEL
    otel_enabled: bool = True
    otel_service_name: str = "governance-api"
    otel_exporter_endpoint: str = "http://localhost:4317"

    # Scan limits
    scan_budget_per_tenant_per_month: int = 10_000
    max_scan_payload_bytes: int = 512_000  # 512 KB

    # Approval
    approval_required_severity: Literal["critical", "high"] = "critical"

    @computed_field
    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()  # type: ignore[call-arg]

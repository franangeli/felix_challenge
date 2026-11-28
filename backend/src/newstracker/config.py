"""Settings loaded from environment / .env, validated at startup (ADR 0007, 0008).

Every variable here must also be documented in `env.example` and asked for by `scripts/setup.sh`.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr, ValidationError, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

LLMProvider = Literal["none", "openai", "anthropic", "google"]

DEFAULT_MODELS: dict[str, str] = {
    "openai": "gpt-4o-mini",
    "anthropic": "claude-haiku-4-5",
    "google": "gemini-2.5-flash",
    "none": "extractive",
}

PROVIDER_KEY_VAR: dict[str, str] = {
    "openai": "OPENAI_API_KEY",
    "anthropic": "ANTHROPIC_API_KEY",
    "google": "GOOGLE_API_KEY",
}


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Database
    postgres_user: str = "newstracker"
    postgres_password: SecretStr = SecretStr("newstracker")
    postgres_db: str = "newstracker"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    database_url_override: str | None = Field(default=None, alias="DATABASE_URL")

    # NewsData.io (ADR 0004)
    newsdata_api_key: SecretStr | None = None
    newsdata_base_url: str = "https://newsdata.io/api/1"
    newsdata_daily_credits: int = Field(default=200, ge=1)
    newsdata_credit_reserve: int = Field(default=20, ge=0)
    newsdata_max_requests_15m: int = Field(default=30, ge=1)
    newsdata_timeout_seconds: float = Field(default=20.0, gt=0)

    # Scheduling (ADR 0007)
    poll_interval_minutes: int = Field(default=15, ge=1, le=1440)
    freshness_floor_hours: float = Field(default=6.0, gt=0)

    # LLM (ADR 0006)
    llm_provider: LLMProvider = "none"
    llm_model: str | None = None
    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = None
    embedding_model: str = "BAAI/bge-small-en-v1.5"

    # Agent Studio (ADR 0011): empty password disables the Studio
    admin_password: SecretStr | None = None
    studio_secret: SecretStr | None = None
    studio_session_hours: int = Field(default=12, ge=1, le=168)

    # Logging
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_format: Literal["json", "console"] = "json"
    service_name: str = "newstracker"

    @field_validator(
        "newsdata_api_key",
        "openai_api_key",
        "anthropic_api_key",
        "google_api_key",
        "admin_password",
        "studio_secret",
        "llm_model",
        "database_url_override",
        mode="before",
    )
    @classmethod
    def _empty_is_unset(cls, value):
        """`KEY=` in .env means "not configured", never an empty secret."""
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _check(self) -> Settings:
        if self.newsdata_credit_reserve >= self.newsdata_daily_credits:
            raise ValueError(
                "NEWSDATA_CREDIT_RESERVE must be lower than NEWSDATA_DAILY_CREDITS "
                f"(got {self.newsdata_credit_reserve} >= {self.newsdata_daily_credits})"
            )
        if self.llm_provider != "none":
            var = PROVIDER_KEY_VAR[self.llm_provider]
            if getattr(self, var.lower()) is None:
                raise ValueError(
                    f"LLM_PROVIDER={self.llm_provider} needs {var}. "
                    "Run `make setup` to add it, or set LLM_PROVIDER=none for the extractive summarizer."
                )
        return self

    @property
    def database_url(self) -> str:
        if self.database_url_override:
            return self.database_url_override
        pwd = self.postgres_password.get_secret_value()
        return (
            f"postgresql+psycopg://{self.postgres_user}:{pwd}"
            f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
        )

    @property
    def resolved_llm_model(self) -> str:
        return self.llm_model or DEFAULT_MODELS[self.llm_provider]

    @property
    def llm_api_key(self) -> str | None:
        if self.llm_provider == "none":
            return None
        secret = getattr(self, PROVIDER_KEY_VAR[self.llm_provider].lower())
        return secret.get_secret_value() if secret else None

    @property
    def daily_budget(self) -> int:
        return self.newsdata_daily_credits - self.newsdata_credit_reserve

    @property
    def polls_per_day(self) -> int:
        return max(1, 1440 // self.poll_interval_minutes)


class ConfigError(RuntimeError):
    """Raised with a human-readable explanation of invalid configuration."""


def format_validation_error(exc: ValidationError) -> str:
    lines = ["Invalid configuration in .env:"]
    for err in exc.errors():
        loc = ".".join(str(p) for p in err["loc"]).upper() or "(settings)"
        lines.append(f"  - {loc}: {err['msg']}")
    lines.append("Fix the values (or run `make setup`) and try again.")
    return "\n".join(lines)


@lru_cache
def get_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as exc:
        raise ConfigError(format_validation_error(exc)) from None

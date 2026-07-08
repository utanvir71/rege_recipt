from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "RageReceipt API"
    app_env: str = "development"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./backend/ragereceipt.db"

    ai_provider: str = "grok"
    xai_api_key: str | None = None
    grok_model: str | None = None
    max_input_chars: int = 500
    max_output_tokens: int = 250
    ai_timeout_seconds: int = 20
    ai_template_fallback: bool = True

    lemon_squeezy_store_id: str | None = None
    lemon_squeezy_api_key: str | None = None
    lemon_squeezy_webhook_secret: str | None = None
    lemon_squeezy_monthly_variant_id: str | None = None
    lemon_squeezy_yearly_variant_id: str | None = None

    frontend_api_base_url: str = Field(
        default="http://localhost:8000/api",
        validation_alias="FRONTEND_API_BASE_URL",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator(
        "xai_api_key",
        "grok_model",
        "lemon_squeezy_store_id",
        "lemon_squeezy_api_key",
        "lemon_squeezy_webhook_secret",
        "lemon_squeezy_monthly_variant_id",
        "lemon_squeezy_yearly_variant_id",
        mode="before",
    )
    @classmethod
    def empty_string_to_none(cls, value: str | None) -> str | None:
        if value == "":
            return None
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()

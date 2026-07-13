from functools import lru_cache

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "RageReceipt API"
    app_env: str = "development"
    api_prefix: str = "/api"
    database_url: str = "sqlite:///./backend/ragereceipt.db"

    jwt_secret_key: SecretStr | None = None
    access_token_expire_days: int = 7
    password_reset_token_expire_minutes: int = 60
    frontend_base_url: str = "http://localhost:3000"

    smtp_host: str | None = None
    smtp_port: int = 587
    smtp_username: str | None = None
    smtp_password: SecretStr | None = None
    smtp_from_email: str | None = None
    smtp_use_tls: bool = True
    smtp_timeout_seconds: int = 10

    ai_provider: str = "grok"
    xai_api_key: SecretStr | None = None
    grok_model: str | None = None
    max_input_chars: int = 500
    max_output_tokens: int = 250
    ai_timeout_seconds: int = 20
    ai_template_fallback: bool = True

    lemon_squeezy_store_id: str | None = None
    lemon_squeezy_api_key: SecretStr | None = None
    lemon_squeezy_webhook_secret: SecretStr | None = None
    lemon_squeezy_monthly_variant_id: str | None = None
    lemon_squeezy_yearly_variant_id: str | None = None
    lemon_squeezy_success_url: str | None = None
    lemon_squeezy_cancel_url: str | None = None

    frontend_api_base_url: str = Field(
        default="http://localhost:8000/api",
        validation_alias="FRONTEND_API_BASE_URL",
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        validate_assignment=True,
    )

    @field_validator(
        "xai_api_key",
        "grok_model",
        "jwt_secret_key",
        "smtp_host",
        "smtp_username",
        "smtp_password",
        "smtp_from_email",
        "lemon_squeezy_store_id",
        "lemon_squeezy_api_key",
        "lemon_squeezy_webhook_secret",
        "lemon_squeezy_monthly_variant_id",
        "lemon_squeezy_yearly_variant_id",
        "lemon_squeezy_success_url",
        "lemon_squeezy_cancel_url",
        mode="before",
    )
    @classmethod
    def empty_string_to_none(cls, value: str | None) -> str | None:
        if value == "":
            return None
        return value

    @model_validator(mode="after")
    def payment_variant_ids_are_distinct(self) -> "Settings":
        monthly = self.lemon_squeezy_monthly_variant_id
        yearly = self.lemon_squeezy_yearly_variant_id
        if monthly is not None and monthly == yearly:
            raise ValueError("Lemon Squeezy variant IDs must be distinct")
        return self


@lru_cache
def get_settings() -> Settings:
    return Settings()

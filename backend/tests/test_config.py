import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_settings_use_safe_phase_zero_defaults():
    settings = Settings(_env_file=None)

    assert settings.app_name == "RageReceipt API"
    assert settings.api_prefix == "/api"
    assert settings.database_url == "sqlite:///./backend/ragereceipt.db"
    assert settings.max_input_chars == 500
    assert settings.max_output_tokens == 250
    assert settings.ai_template_fallback is True
    assert settings.xai_api_key is None


def test_settings_repr_masks_secret_values():
    secrets = {
        "jwt_secret_key": "test-jwt-secret",
        "smtp_password": "test-smtp-secret",
        "xai_api_key": "test-xai-secret",
        "lemon_squeezy_api_key": "test-lemon-api-secret",
        "lemon_squeezy_webhook_secret": "test-lemon-webhook-secret",
    }

    rendered = repr(Settings(_env_file=None, **secrets))

    for secret in secrets.values():
        assert secret not in rendered


def test_payment_variant_ids_must_be_distinct():
    with pytest.raises(ValidationError):
        Settings(
            _env_file=None,
            lemon_squeezy_monthly_variant_id="1001",
            lemon_squeezy_yearly_variant_id="1001",
        )

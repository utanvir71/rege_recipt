from app.core.config import Settings


def test_settings_use_safe_phase_zero_defaults():
    settings = Settings()

    assert settings.app_name == "RageReceipt API"
    assert settings.api_prefix == "/api"
    assert settings.database_url == "sqlite:///./backend/ragereceipt.db"
    assert settings.max_input_chars == 500
    assert settings.max_output_tokens == 250
    assert settings.ai_template_fallback is True
    assert settings.xai_api_key is None

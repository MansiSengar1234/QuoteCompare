"""Tests for environment-based application settings."""

from core.config import Settings


def test_settings_read_application_name_from_environment(monkeypatch) -> None:
    monkeypatch.setenv("APP_NAME", "Test QuoteCompare")

    settings = Settings(_env_file=None)

    assert settings.app_name == "Test QuoteCompare"

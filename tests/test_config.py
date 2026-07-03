import os

import pytest

from config import AppConfig, ConfigError


def test_from_env_loads_required_settings(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1")
    monkeypatch.setenv("OPENAI_MODEL", "deepseek-chat")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("STREAMLIT_SERVER_PORT", "8501")

    config = AppConfig.from_env(load_dotenv_file=False)

    assert config.openai_base_url == "https://api.deepseek.com/v1"
    assert config.openai_model == "deepseek-chat"
    assert config.openai_api_key == "test-key"
    assert config.streamlit_server_port == 8501


def test_from_env_raises_when_required_env_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    for key in ["OPENAI_BASE_URL", "OPENAI_MODEL", "OPENAI_API_KEY", "STREAMLIT_SERVER_PORT"]:
        monkeypatch.delenv(key, raising=False)

    with pytest.raises(ConfigError) as exc_info:
        AppConfig.from_env(load_dotenv_file=False)

    assert "OPENAI_BASE_URL" in str(exc_info.value)
    assert "OPENAI_MODEL" in str(exc_info.value)
    assert "OPENAI_API_KEY" in str(exc_info.value)


def test_from_env_raises_when_port_invalid(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.deepseek.com/v1")
    monkeypatch.setenv("OPENAI_MODEL", "deepseek-chat")
    monkeypatch.setenv("OPENAI_API_KEY", "test-key")
    monkeypatch.setenv("STREAMLIT_SERVER_PORT", "70000")

    with pytest.raises(ConfigError) as exc_info:
        AppConfig.from_env(load_dotenv_file=False)

    assert "1 到 65535" in str(exc_info.value)

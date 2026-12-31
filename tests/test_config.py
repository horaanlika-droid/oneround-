import pytest

from bot.config import ConfigError, load_settings


def test_loads_token_and_admin(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123:abc")
    monkeypatch.setenv("ADMIN_ID", "42")
    s = load_settings()
    assert s.bot_token == "123:abc"
    assert s.admin_id == 42


def test_missing_token(monkeypatch):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.setenv("ADMIN_ID", "42")
    with pytest.raises(ConfigError):
        load_settings()


def test_missing_admin(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123:abc")
    monkeypatch.delenv("ADMIN_ID", raising=False)
    with pytest.raises(ConfigError):
        load_settings()


def test_bad_admin_id(monkeypatch):
    monkeypatch.setenv("BOT_TOKEN", "123:abc")
    monkeypatch.setenv("ADMIN_ID", "abc")
    with pytest.raises(ConfigError):
        load_settings()

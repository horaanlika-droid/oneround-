import json

import pytest

from bot.config import ConfigError, load_settings, load_userbot_config


def _write(tmp_path, data):
    p = tmp_path / "config.json"
    p.write_text(json.dumps(data), encoding="utf-8")
    return p


def test_loads_env_and_userbot(monkeypatch, tmp_path):
    monkeypatch.setenv("BOT_TOKEN", "123:abc")
    monkeypatch.setenv("ADMIN_ID", "42")
    path = _write(tmp_path, {"api_id": 1, "api_hash": "h", "session_name": "data/x"})
    s = load_settings(path)
    assert s.bot_token == "123:abc"
    assert s.admin_id == 42
    assert s.userbot.api_id == 1
    assert s.userbot.api_hash == "h"
    assert s.userbot.session_name == "data/x"


def test_missing_token(monkeypatch, tmp_path):
    monkeypatch.delenv("BOT_TOKEN", raising=False)
    monkeypatch.setenv("ADMIN_ID", "42")
    with pytest.raises(ConfigError):
        load_settings(_write(tmp_path, {"api_id": 1, "api_hash": "h"}))


def test_bad_admin_id(monkeypatch, tmp_path):
    monkeypatch.setenv("BOT_TOKEN", "123:abc")
    monkeypatch.setenv("ADMIN_ID", "abc")
    with pytest.raises(ConfigError):
        load_settings(_write(tmp_path, {"api_id": 1, "api_hash": "h"}))


def test_missing_config_file(tmp_path):
    with pytest.raises(ConfigError):
        load_userbot_config(tmp_path / "nope.json")


def test_empty_api_hash(tmp_path):
    with pytest.raises(ConfigError):
        load_userbot_config(_write(tmp_path, {"api_id": 1, "api_hash": " "}))


def test_default_session_name(tmp_path):
    cfg = load_userbot_config(_write(tmp_path, {"api_id": "5", "api_hash": "h"}))
    assert cfg.api_id == 5
    assert cfg.session_name == "data/userbot"

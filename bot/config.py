"""Конфигурация.

Переменные окружения (или .env):
  BOT_TOKEN, ADMIN_ID                 — обязательны;
  API_ID, API_HASH                    — данные приложения с my.telegram.org;
  SESSION_STRING                      — сессия личного аккаунта (создаётся через bot.login).

Если API_ID/API_HASH не заданы в окружении, они читаются из config.json
(см. config.example.json). Файл не коммитится.
"""

import json
import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

CONFIG_PATH = Path("config.json")  # относительно рабочей директории (в Docker это /app)


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class UserbotConfig:
    api_id: int
    api_hash: str
    session_name: str
    session_string: str | None = None


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_id: int
    userbot: UserbotConfig


def _load_env() -> tuple[str, int]:
    token = os.getenv("BOT_TOKEN", "").strip()
    admin_raw = os.getenv("ADMIN_ID", "").strip()

    if not token:
        raise ConfigError("Не задан BOT_TOKEN в переменных окружения или .env")
    if not admin_raw:
        raise ConfigError("Не задан ADMIN_ID в переменных окружения или .env")
    try:
        admin_id = int(admin_raw)
    except ValueError as exc:
        raise ConfigError("ADMIN_ID должен быть числом (Telegram ID)") from exc
    return token, admin_id


def _load_userbot_env() -> UserbotConfig | None:
    api_id_raw = os.getenv("API_ID", "").strip()
    api_hash = os.getenv("API_HASH", "").strip()
    if not api_id_raw and not api_hash:
        return None
    if not api_id_raw or not api_hash:
        raise ConfigError("Для аккаунта нужны обе переменные: API_ID и API_HASH")
    try:
        api_id = int(api_id_raw)
    except ValueError as exc:
        raise ConfigError("API_ID должен быть числом") from exc
    session_string = os.getenv("SESSION_STRING", "").strip() or None
    return UserbotConfig(
        api_id=api_id,
        api_hash=api_hash,
        session_name="data/userbot",
        session_string=session_string,
    )


def load_userbot_config(path: Path = CONFIG_PATH) -> UserbotConfig:
    from_env = _load_userbot_env()
    if from_env is not None:
        return from_env

    if path.is_dir():
        raise ConfigError(
            f"{path.resolve()} — это папка, а не файл. Удалите её (rm -r config.json) "
            "и создайте файл: ./setup.sh"
        )
    if not path.exists():
        raise ConfigError(
            f"Файл {path.resolve()} не найден.\n"
            "Задайте API_ID и API_HASH в переменных окружения или выполните ./setup.sh "
            "и заполните config.json."
        )
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"{path} содержит некорректный JSON") from exc

    try:
        api_id = int(data["api_id"])
        api_hash = str(data["api_hash"]).strip()
    except (KeyError, ValueError) as exc:
        raise ConfigError("В config.json нужны api_id (число) и api_hash") from exc
    if not api_hash:
        raise ConfigError("api_hash в config.json пустой")

    session_name = str(data.get("session_name") or "data/userbot")
    session_string = str(data.get("session_string") or "").strip() or None
    return UserbotConfig(
        api_id=api_id,
        api_hash=api_hash,
        session_name=session_name,
        session_string=session_string,
    )


def load_settings(path: Path = CONFIG_PATH) -> Settings:
    token, admin_id = _load_env()
    return Settings(bot_token=token, admin_id=admin_id, userbot=load_userbot_config(path))

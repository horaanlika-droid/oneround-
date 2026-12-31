"""Конфигурация.

В переменных окружения (или .env) — только BOT_TOKEN и ADMIN_ID.
Данные личного аккаунта (api_id, api_hash, путь к сессии) — в config.json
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


def load_userbot_config(path: Path = CONFIG_PATH) -> UserbotConfig:
    if path.is_dir():
        raise ConfigError(
            f"{path.resolve()} — это папка, а не файл. Удалите её (rm -r config.json) "
            "и создайте файл: ./setup.sh"
        )
    if not path.exists():
        raise ConfigError(
            f"Файл {path.resolve()} не найден.\n"
            "Выполните ./setup.sh и заполните config.json (api_id, api_hash)."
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
    return UserbotConfig(api_id=api_id, api_hash=api_hash, session_name=session_name)


def load_settings(path: Path = CONFIG_PATH) -> Settings:
    token, admin_id = _load_env()
    return Settings(bot_token=token, admin_id=admin_id, userbot=load_userbot_config(path))

"""Конфигурация. В переменных окружения (или .env) нужны только BOT_TOKEN и ADMIN_ID."""

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


class ConfigError(RuntimeError):
    pass


@dataclass(frozen=True)
class Settings:
    bot_token: str
    admin_id: int


def load_settings() -> Settings:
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

    return Settings(bot_token=token, admin_id=admin_id)

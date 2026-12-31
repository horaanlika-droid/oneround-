"""Одноразовый вход личного аккаунта: создаёт файл сессии.

Запуск:  python -m bot.login
"""

import asyncio

from telethon import TelegramClient

from bot.config import load_userbot_config


async def main() -> None:
    cfg = load_userbot_config()
    client = TelegramClient(cfg.session_name, cfg.api_id, cfg.api_hash)
    await client.start()  # спросит номер телефона и код из Telegram (и пароль 2FA, если есть)
    me = await client.get_me()
    print(f"Готово: вход выполнен как {me.first_name} (id={me.id}). Сессия: {cfg.session_name}.session")
    await client.disconnect()


if __name__ == "__main__":
    asyncio.run(main())

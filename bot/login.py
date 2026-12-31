"""Одноразовый вход личного аккаунта.

Запуск:  python -m bot.login
Выводит SESSION_STRING: задайте её в переменных окружения хоста.
"""

import asyncio

from telethon import TelegramClient
from telethon.sessions import StringSession

from bot.config import load_userbot_config


async def main() -> None:
    cfg = load_userbot_config()
    client = TelegramClient(StringSession(), cfg.api_id, cfg.api_hash)
    await client.start()  # спросит номер телефона и код из Telegram (и пароль 2FA, если есть)
    me = await client.get_me()
    session_string = client.session.save()
    await client.disconnect()

    print(f"\nГотово: вход выполнен как {me.first_name} (id={me.id}).")
    print("Добавьте переменную окружения SESSION_STRING со значением:\n")
    print(session_string)
    print("\nСтрока даёт полный доступ к аккаунту, не публикуйте её.")


if __name__ == "__main__":
    asyncio.run(main())

"""Отправка кружков от имени личного аккаунта администратора (Telethon / MTProto).

Аккаунт входит один раз через `python -m bot.login`, который выводит строку
сессии (SESSION_STRING). Без SESSION_STRING используется файл сессии.
"""

import logging
from pathlib import Path

from telethon import TelegramClient
from telethon.errors import RPCError
from telethon.sessions import StringSession
from telethon.tl.types import DocumentAttributeVideo

from bot.config import UserbotConfig
from bot.converter import VIDEO_NOTE_SIZE, probe_duration
from bot.recipient import Recipient

logger = logging.getLogger(__name__)


class UserbotError(RuntimeError):
    pass


class Userbot:
    def __init__(self, cfg: UserbotConfig) -> None:
        if cfg.session_string:
            session: str | StringSession = StringSession(cfg.session_string)
        else:
            session_path = Path(cfg.session_name)
            session_path.parent.mkdir(parents=True, exist_ok=True)
            session = str(session_path)
        self.client = TelegramClient(session, cfg.api_id, cfg.api_hash)

    async def start(self) -> None:
        await self.client.connect()
        if not await self.client.is_user_authorized():
            await self.client.disconnect()
            raise UserbotError(
                "Личный аккаунт не авторизован. Выполните bot.login и задайте "
                "SESSION_STRING (или проверьте файл сессии)."
            )
        me = await self.client.get_me()
        logger.info("Userbot авторизован как %s (id=%s)", me.username or me.first_name, me.id)

    async def close(self) -> None:
        await self.client.disconnect()

    async def resolve(self, recipient: Recipient):
        try:
            # И ID, и @username передаются в get_entity (username без @ тоже работает)
            return await self.client.get_entity(recipient.value)
        except (ValueError, RPCError) as exc:
            raise UserbotError(
                "Не удалось найти получателя. Для ID он должен быть в списке "
                "диалогов аккаунта; для @username проверьте написание."
            ) from exc

    async def send_video_note(self, recipient: Recipient, video_path: Path) -> None:
        entity = await self.resolve(recipient)
        duration = await probe_duration(video_path)
        attributes = [
            DocumentAttributeVideo(
                duration=duration,
                w=VIDEO_NOTE_SIZE,
                h=VIDEO_NOTE_SIZE,
                round_message=True,
                supports_streaming=True,
            )
        ]
        try:
            await self.client.send_file(
                entity,
                str(video_path),
                video_note=True,
                attributes=attributes,
                supports_streaming=True,
            )
        except RPCError as exc:
            raise UserbotError(f"Telegram отклонил отправку: {exc.__class__.__name__}") from exc

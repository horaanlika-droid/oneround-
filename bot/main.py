"""Точка входа.

Админ присылает видео → бот конвертирует его в кружок (video_note) и присылает
обратно в чат с админом. Дальше админ пересылает кружок получателю сам.
"""

import asyncio
import logging
import uuid
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import BaseFilter, CommandStart
from aiogram.types import Document, FSInputFile, Message

from bot.config import ConfigError, Settings, load_settings
from bot.converter import ConversionError, convert_to_video_note, probe_duration
from bot.converter import VIDEO_NOTE_SIZE
from bot.ffmpeg import FFmpegNotFoundError, get_ffmpeg_path

logger = logging.getLogger(__name__)

TMP_DIR = Path("tmp")


class IsAdmin(BaseFilter):
    def __init__(self, admin_id: int) -> None:
        self.admin_id = admin_id

    async def __call__(self, event: Message) -> bool:
        return event.from_user is not None and event.from_user.id == self.admin_id


def is_video_document(doc: Document | None) -> bool:
    """Фильтр получает значение поля `document`, а не сообщение (может быть None)."""
    return bool(doc and doc.mime_type and doc.mime_type.startswith("video/"))


def make_router(admin_id: int) -> Router:
    router = Router(name="admin")
    router.message.filter(IsAdmin(admin_id))

    @router.message(CommandStart())
    async def cmd_start(message: Message) -> None:
        await message.answer(
            "Пришлите видео или видео-файл. Я сделаю из него кружок и пришлю сюда. "
            "Дальше перешлите его получателю."
        )

    @router.message(F.video | F.video_note | F.document.func(is_video_document))
    async def got_video(message: Message, bot: Bot) -> None:
        TMP_DIR.mkdir(parents=True, exist_ok=True)
        job_id = uuid.uuid4().hex
        src = TMP_DIR / f"{job_id}_src"
        dst = TMP_DIR / f"{job_id}.mp4"

        status = await message.answer("Конвертирую видео…")
        try:
            file_obj = message.video or message.video_note or message.document
            await bot.download(file_obj, destination=src)
            await convert_to_video_note(src, dst)
            duration = await probe_duration(dst)
            await message.answer_video_note(
                video_note=FSInputFile(dst),
                duration=duration,
                length=VIDEO_NOTE_SIZE,
            )
            await status.edit_text("Готово. Перешлите кружок получателю.")
        except ConversionError as exc:
            await status.edit_text(f"Ошибка: {exc}")
        except TelegramAPIError as exc:
            logger.exception("Telegram отклонил скачивание или отправку")
            await status.edit_text(
                f"Не удалось обработать файл: {exc}. Bot API принимает файлы до 20 МБ."
            )
        except Exception as exc:  # чтобы админ всегда получал ответ, а не тишину
            logger.exception("Неожиданная ошибка при обработке видео")
            await status.edit_text(f"Внутренняя ошибка: {exc.__class__.__name__}. См. логи.")
        finally:
            src.unlink(missing_ok=True)
            dst.unlink(missing_ok=True)

    return router


async def run() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        settings: Settings = load_settings()
    except ConfigError as exc:
        raise SystemExit(f"Ошибка конфигурации:\n{exc}") from None

    try:
        ffmpeg_path = get_ffmpeg_path()
    except FFmpegNotFoundError as exc:
        raise SystemExit(str(exc)) from None
    logger.info("ffmpeg: %s", ffmpeg_path)

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(make_router(settings.admin_id))

    logger.info("Бот запущен, админ: %s", settings.admin_id)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(run())

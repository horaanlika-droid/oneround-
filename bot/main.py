"""Точка входа: админ присылает видео, бот делает из него кружок и отправляет получателю."""

import asyncio
import logging
import shutil
import uuid
from pathlib import Path

from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramAPIError
from aiogram.filters import BaseFilter, Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import Message

from bot.config import ConfigError, Settings, load_settings
from bot.converter import ConversionError, convert_to_video_note
from bot.recipient import RecipientError, parse_recipient
from bot.userbot import Userbot, UserbotError

logger = logging.getLogger(__name__)

TMP_DIR = Path("tmp")


class AdminStates(StatesGroup):
    waiting_recipient = State()


class IsAdmin(BaseFilter):
    def __init__(self, admin_id: int) -> None:
        self.admin_id = admin_id

    async def __call__(self, event: Message) -> bool:
        return event.from_user is not None and event.from_user.id == self.admin_id


def is_video_document(message: Message) -> bool:
    doc = message.document
    return bool(doc and doc.mime_type and doc.mime_type.startswith("video/"))


def make_router(admin_id: int) -> Router:
    router = Router(name="admin")
    admin_only = IsAdmin(admin_id)
    router.message.filter(admin_only)

    @router.message(CommandStart())
    async def cmd_start(message: Message, state: FSMContext) -> None:
        await state.clear()
        await message.answer(
            "Пришлите видео (или видео-файлом). Я сделаю из него кружок, "
            "затем спрошу получателя: числовой ID или @username.\n\n"
            "/cancel — отменить текущую операцию."
        )

    @router.message(Command("cancel"))
    async def cmd_cancel(message: Message, state: FSMContext) -> None:
        await _cleanup(state)
        await state.clear()
        await message.answer("Отменено.")

    @router.message(F.video | F.video_note | F.document.func(is_video_document))
    async def got_video(message: Message, bot: Bot, state: FSMContext) -> None:
        await _cleanup(state)  # предыдущее видео больше не нужно
        TMP_DIR.mkdir(parents=True, exist_ok=True)
        job_id = uuid.uuid4().hex
        src = TMP_DIR / f"{job_id}_src"
        dst = TMP_DIR / f"{job_id}.mp4"

        status = await message.answer("Скачиваю и конвертирую видео…")
        try:
            file_obj = message.video or message.video_note or message.document
            await bot.download(file_obj, destination=src)
            await convert_to_video_note(src, dst)
        except ConversionError as exc:
            await status.edit_text(f"Ошибка: {exc}")
            return
        except TelegramAPIError:
            logger.exception("Не удалось скачать файл")
            await status.edit_text(
                "Не удалось скачать файл. Telegram Bot API принимает файлы до 20 МБ."
            )
            return
        finally:
            src.unlink(missing_ok=True)

        await state.set_state(AdminStates.waiting_recipient)
        await state.update_data(video_path=str(dst))
        await status.edit_text(
            "Кружок готов. Укажите получателя: числовой ID или @username.\n"
            "/cancel — отменить."
        )

    @router.message(AdminStates.waiting_recipient, F.text)
    async def got_recipient(message: Message, userbot: Userbot, state: FSMContext) -> None:
        try:
            recipient = parse_recipient(message.text or "")
        except RecipientError as exc:
            await message.answer(str(exc))
            return

        data = await state.get_data()
        video_path = Path(data.get("video_path", ""))
        if not video_path.exists():
            await state.clear()
            await message.answer("Видео не найдено, пришлите его заново.")
            return

        try:
            await userbot.send_video_note(recipient, video_path)
        except (UserbotError, OSError) as exc:
            logger.warning("Отправка не удалась: %s", exc)
            await message.answer(f"Не удалось отправить кружок: {exc}\nПопробуйте другого получателя или /cancel.")
            return

        await _cleanup(state)
        await state.clear()
        await message.answer("Кружок отправлен.")

    @router.message(AdminStates.waiting_recipient)
    async def waiting_non_text(message: Message) -> None:
        await message.answer("Ожидаю получателя текстом: числовой ID или @username.")

    return router


async def _cleanup(state: FSMContext) -> None:
    data = await state.get_data()
    path = data.get("video_path")
    if path:
        Path(path).unlink(missing_ok=True)


async def run() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    try:
        settings: Settings = load_settings()
    except ConfigError as exc:
        raise SystemExit(f"Ошибка конфигурации:\n{exc}") from None

    if shutil.which("ffmpeg") is None or shutil.which("ffprobe") is None:
        raise SystemExit("ffmpeg/ffprobe не найдены в PATH. Установите ffmpeg.")

    userbot = Userbot(settings.userbot)
    try:
        await userbot.start()
    except UserbotError as exc:
        raise SystemExit(str(exc)) from None

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp["userbot"] = userbot  # попадает в аргументы хендлеров
    dp.include_router(make_router(settings.admin_id))

    logger.info("Бот запущен, админ: %s", settings.admin_id)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()
        await userbot.close()


if __name__ == "__main__":
    asyncio.run(run())

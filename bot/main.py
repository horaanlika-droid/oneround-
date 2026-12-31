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
from aiogram.types import FSInputFile, Message

from bot.config import Settings, load_settings
from bot.converter import ConversionError, convert_to_video_note
from bot.recipient import ChatId, RecipientError, Username, parse_recipient

logger = logging.getLogger(__name__)

TMP_DIR = Path("tmp")
VIDEO_NOTE_LENGTH = 640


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
    async def got_recipient(message: Message, bot: Bot, state: FSMContext) -> None:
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
            chat_id = await _resolve(bot, recipient)
            await bot.send_video_note(
                chat_id=chat_id,
                video_note=FSInputFile(video_path),
                length=VIDEO_NOTE_LENGTH,
            )
        except TelegramAPIError as exc:
            logger.warning("Отправка не удалась: %s", exc)
            await message.answer(
                "Не удалось отправить кружок. Проверьте получателя: "
                "получатель должен был запустить бота (для отправки по @username бот "
                "должен знать пользователя), либо укажите числовой ID.\n"
                f"Детали: {exc}"
            )
            return

        await _cleanup(state)
        await state.clear()
        await message.answer("Кружок отправлен.")

    @router.message(AdminStates.waiting_recipient)
    async def waiting_non_text(message: Message) -> None:
        await message.answer("Ожидаю получателя текстом: числовой ID или @username.")

    return router


async def _resolve(bot: Bot, recipient: ChatId | Username) -> int | str:
    if isinstance(recipient, ChatId):
        return recipient.value
    chat = await bot.get_chat(f"@{recipient.value}")
    return chat.id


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
    settings: Settings = load_settings()

    if shutil.which("ffmpeg") is None:
        raise SystemExit("ffmpeg не найден в PATH. Установите ffmpeg.")

    bot = Bot(
        token=settings.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(make_router(settings.admin_id))

    logger.info("Бот запущен, админ: %s", settings.admin_id)
    try:
        await dp.start_polling(bot)
    finally:
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(run())

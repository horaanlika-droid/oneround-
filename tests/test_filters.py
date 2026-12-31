"""Фильтр видео-сообщений не должен падать на текстовых сообщениях."""

from datetime import datetime

from aiogram import F
from aiogram.types import Chat, Document, Message, User

from bot.main import is_video_document

VIDEO_FILTER = F.video | F.video_note | F.document.func(is_video_document)


def _message(**kwargs) -> Message:
    return Message(
        message_id=1,
        date=datetime(2026, 1, 1),
        chat=Chat(id=1, type="private"),
        from_user=User(id=1, is_bot=False, first_name="a"),
        **kwargs,
    )


def test_text_message_does_not_match_and_does_not_crash():
    assert VIDEO_FILTER.resolve(_message(text="привет")) is not True


def test_video_document_matches():
    doc = Document(file_id="x", file_unique_id="y", mime_type="video/mp4")
    assert VIDEO_FILTER.resolve(_message(document=doc))


def test_non_video_document_does_not_match():
    doc = Document(file_id="x", file_unique_id="y", mime_type="application/pdf")
    assert not VIDEO_FILTER.resolve(_message(document=doc))

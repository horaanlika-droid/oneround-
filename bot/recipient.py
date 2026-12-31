"""Разбор получателя: числовой ID или @username."""

import re
from dataclasses import dataclass
from typing import Union

USERNAME_RE = re.compile(r"^@?([A-Za-z][A-Za-z0-9_]{4,31})$")


class RecipientError(ValueError):
    pass


@dataclass(frozen=True)
class ChatId:
    value: int


@dataclass(frozen=True)
class Username:
    value: str  # без @


Recipient = Union[ChatId, Username]


def parse_recipient(raw: str) -> Recipient:
    text = raw.strip()
    if not text:
        raise RecipientError("Пустой ввод")

    if text.lstrip("-").isdigit():
        return ChatId(int(text))

    match = USERNAME_RE.match(text)
    if match:
        return Username(match.group(1))

    raise RecipientError(
        "Не удалось распознать получателя. Пришлите числовой ID или @username."
    )

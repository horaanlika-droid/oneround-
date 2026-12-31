import pytest

from bot.recipient import ChatId, RecipientError, Username, parse_recipient


def test_numeric_id():
    assert parse_recipient(" 123456789 ") == ChatId(123456789)


def test_negative_id():
    assert parse_recipient("-100123") == ChatId(-100123)


@pytest.mark.parametrize("raw", ["@some_user", "some_user"])
def test_username(raw):
    assert parse_recipient(raw) == Username("some_user")


@pytest.mark.parametrize("raw", ["", "@a", "hello world", "@1abcdef"])
def test_invalid(raw):
    with pytest.raises(RecipientError):
        parse_recipient(raw)

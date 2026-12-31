"""Поиск ffmpeg.

Сначала берётся ffmpeg из PATH (если установлен в системе). Если его нет,
используется бинарник, который поставляется вместе с пакетом imageio-ffmpeg.
Так бот работает без системной установки ffmpeg.
"""

import re
import shutil
from functools import lru_cache

_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")


class FFmpegNotFoundError(RuntimeError):
    pass


@lru_cache(maxsize=1)
def get_ffmpeg_path() -> str:
    system = shutil.which("ffmpeg")
    if system:
        return system
    try:
        import imageio_ffmpeg
    except ImportError as exc:  # pragma: no cover - зависит от окружения
        raise FFmpegNotFoundError("ffmpeg не найден: установите его или пакет imageio-ffmpeg") from exc
    return imageio_ffmpeg.get_ffmpeg_exe()


def parse_duration(ffmpeg_stderr: str) -> float | None:
    """Достаёт длительность из вывода `ffmpeg -i файл` (строка "Duration: HH:MM:SS.xx")."""
    match = _DURATION_RE.search(ffmpeg_stderr)
    if not match:
        return None
    hours, minutes, seconds = match.groups()
    return int(hours) * 3600 + int(minutes) * 60 + float(seconds)

"""Конвертация видео в формат video_note (кружок) Telegram.

Требования video_note: квадрат 1:1, не более 640x640, не длиннее 60 секунд,
контейнер MP4 (H.264 + опционально AAC).
"""

import asyncio
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

VIDEO_NOTE_SIZE = 640
VIDEO_NOTE_MAX_SECONDS = 60
FFMPEG_TIMEOUT_SECONDS = 300


class ConversionError(RuntimeError):
    pass


def build_ffmpeg_args(src: Path, dst: Path, max_seconds: int = VIDEO_NOTE_MAX_SECONDS) -> list[str]:
    """Собирает аргументы ffmpeg: центр-кроп в квадрат, масштаб 640x640, обрезка по длине."""
    size = VIDEO_NOTE_SIZE
    vf = (
        "crop='min(iw,ih)':'min(iw,ih)',"
        f"scale={size}:{size}:force_original_aspect_ratio=increase,"
        f"crop={size}:{size},"
        "setsar=1"
    )
    return [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(src),
        "-t", str(max_seconds),
        "-vf", vf,
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "28",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "96k", "-ac", "1",
        "-movflags", "+faststart",
        str(dst),
    ]


def build_ffprobe_args(path: Path) -> list[str]:
    return [
        "ffprobe", "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]


async def _run(args: list[str], timeout: int) -> tuple[int, bytes, bytes]:
    try:
        proc = await asyncio.create_subprocess_exec(
            *args,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except FileNotFoundError as exc:
        raise ConversionError(f"{args[0]} не установлен на сервере") from exc

    try:
        out, err = await asyncio.wait_for(proc.communicate(), timeout=timeout)
    except asyncio.TimeoutError as exc:
        proc.kill()
        await proc.wait()
        raise ConversionError("Операция заняла слишком много времени") from exc
    return proc.returncode or 0, out, err


async def convert_to_video_note(src: Path, dst: Path) -> Path:
    """Конвертирует видео `src` в MP4 `dst`, пригодный для video_note."""
    dst.parent.mkdir(parents=True, exist_ok=True)
    logger.info("ffmpeg: %s -> %s", src.name, dst.name)

    code, _, err = await _run(build_ffmpeg_args(src, dst), FFMPEG_TIMEOUT_SECONDS)
    if code != 0 or not dst.exists() or dst.stat().st_size == 0:
        logger.error("ffmpeg failed: %s", err.decode(errors="replace")[-2000:])
        raise ConversionError("Не удалось конвертировать видео")
    return dst


async def probe_duration(path: Path) -> int:
    """Длительность файла в секундах (округление вверх)."""
    import math

    code, out, _ = await _run(build_ffprobe_args(path), 30)
    if code != 0:
        raise ConversionError("Не удалось определить длительность видео")
    try:
        return max(1, math.ceil(float(out.decode().strip())))
    except ValueError as exc:
        raise ConversionError("Не удалось определить длительность видео") from exc

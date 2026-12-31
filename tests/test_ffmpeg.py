import subprocess
from pathlib import Path

import pytest

from bot.converter import convert_to_video_note, probe_duration
from bot.ffmpeg import get_ffmpeg_path, parse_duration


def test_parse_duration():
    err = "  Duration: 00:01:05.50, start: 0.000000, bitrate: 900 kb/s"
    assert parse_duration(err) == pytest.approx(65.5)


def test_parse_duration_missing():
    assert parse_duration("no info") is None


def test_ffmpeg_found():
    assert Path(get_ffmpeg_path()).exists()


@pytest.mark.asyncio
async def test_real_conversion(tmp_path):
    """Реальная конвертация: генерируем тестовое видео 16:9 и превращаем в кружок."""
    src = tmp_path / "in.mp4"
    subprocess.run(
        [get_ffmpeg_path(), "-y", "-hide_banner", "-loglevel", "error",
         "-f", "lavfi", "-i", "testsrc=size=640x360:rate=25:duration=3",
         "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(src)],
        check=True,
    )
    dst = tmp_path / "out.mp4"
    await convert_to_video_note(src, dst)
    assert dst.exists() and dst.stat().st_size > 0
    assert await probe_duration(dst) == 3

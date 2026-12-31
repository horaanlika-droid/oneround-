from pathlib import Path

from bot.converter import VIDEO_NOTE_MAX_SECONDS, VIDEO_NOTE_SIZE, build_ffmpeg_args


def test_ffmpeg_args_make_square_capped_video_note():
    args = build_ffmpeg_args(Path("in.mov"), Path("out.mp4"))
    vf = args[args.index("-vf") + 1]
    assert f"scale={VIDEO_NOTE_SIZE}:{VIDEO_NOTE_SIZE}" in vf
    assert f"crop={VIDEO_NOTE_SIZE}:{VIDEO_NOTE_SIZE}" in vf
    assert args[args.index("-t") + 1] == str(VIDEO_NOTE_MAX_SECONDS)
    assert args[args.index("-pix_fmt") + 1] == "yuv420p"
    assert args[-1] == "out.mp4"

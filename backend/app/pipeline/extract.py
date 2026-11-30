"""Stage 1 — probe the upload and extract 16 kHz mono WAV with FFmpeg.

Uses the system ``ffmpeg`` when available, otherwise the binary bundled with the
``imageio-ffmpeg`` pip package, so the app also runs on machines without FFmpeg.
"""
from __future__ import annotations

import logging
import re
import shutil
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

log = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv", ".mp3", ".wav", ".m4a"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".webm", ".mkv"}


class MediaError(Exception):
    """Raised for corrupted / unsupported media, with a user-friendly message."""


@dataclass
class MediaInfo:
    duration_s: float
    has_video: bool
    width: int | None = None
    height: int | None = None


@lru_cache
def ffmpeg_exe() -> str:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception as e:  # pragma: no cover - depends on environment
        raise MediaError("FFmpeg was not found. Install FFmpeg or `pip install imageio-ffmpeg`.") from e


_DURATION_RE = re.compile(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)")
_VIDEO_RE = re.compile(r"Stream #\S+.*?Video:.*?(\d{2,5})x(\d{2,5})")


def parse_probe_output(stderr: str) -> MediaInfo:
    """Parse the stderr of ``ffmpeg -i file`` (we avoid requiring ffprobe)."""
    m = _DURATION_RE.search(stderr)
    if not m:
        raise MediaError("Could not read this file. It may be corrupted or in an unsupported format.")
    h, mi, s = m.groups()
    duration = int(h) * 3600 + int(mi) * 60 + float(s)
    has_video, w, hgt = False, None, None
    for line in stderr.splitlines():
        if "Video:" in line and "attached pic" not in line:  # ignore album-art in mp3/m4a
            vm = _VIDEO_RE.search(line)
            has_video = True
            if vm:
                w, hgt = int(vm.group(1)), int(vm.group(2))
            break
    if "Audio:" not in stderr:
        raise MediaError("This file has no audio track, so the interview cannot be analyzed.")
    return MediaInfo(duration_s=duration, has_video=has_video, width=w, height=hgt)


def probe(path: Path) -> MediaInfo:
    proc = subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-i", str(path)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    info = parse_probe_output(proc.stderr)
    if info.duration_s <= 0.5:
        raise MediaError("The recording is too short to analyze.")
    log.info("probe: duration=%.1fs video=%s", info.duration_s, info.has_video)
    return info


def extract_audio(src: Path, dst: Path) -> Path:
    """Extract 16 kHz mono PCM WAV."""
    proc = subprocess.run(
        [ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
         "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(dst)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    if proc.returncode != 0 or not dst.exists() or dst.stat().st_size < 1000:
        log.error("ffmpeg failed: %s", proc.stderr[-2000:])
        raise MediaError("Audio could not be extracted. The file may be corrupted.")
    log.info("extracted audio -> %s", dst)
    return dst

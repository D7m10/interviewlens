"""Very small file-based job store: one folder per job under ``backend/data/jobs/<job_id>/``.

Files per job:
    status.json        stage, progress, error, original filename
    source.<ext>       uploaded recording
    audio.wav          16 kHz mono audio
    transcript.json    words with timestamps (faster-whisper)
    vad.json           speech segments (Silero VAD)
    audio_frames.npz   frame-level loudness / pitch
    video_frames.npz   frame-level landmarks (only for video)
    segments.json      question/answer boundaries
    content.json       per-answer content flags
    report.json        final report
"""
from __future__ import annotations

import json
import os
import re
import shutil
import tempfile
import time
import uuid
from pathlib import Path
from typing import Any

from .config import get_settings

STAGES = [
    "queued",
    "extracting_audio",
    "transcribing",
    "segmenting",
    "audio_analysis",
    "video_analysis",
    "answer_analysis",
    "change_detection",
    "done",
]
STAGE_PROGRESS = {
    "queued": 0,
    "extracting_audio": 5,
    "transcribing": 15,
    "segmenting": 50,
    "audio_analysis": 58,
    "video_analysis": 66,
    "answer_analysis": 85,
    "change_detection": 95,
    "done": 100,
}

_JOB_ID_RE = re.compile(r"^[a-f0-9]{32}$")


def new_job_id() -> str:
    return uuid.uuid4().hex


def valid_job_id(job_id: str) -> bool:
    return bool(_JOB_ID_RE.match(job_id))


def job_dir(job_id: str) -> Path:
    if not valid_job_id(job_id):
        raise ValueError("invalid job id")
    return get_settings().jobs_dir / job_id


def write_json(path: Path, data: Any) -> None:
    """Atomic JSON write (avoids half-written files being read by the status poller)."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    for _ in range(5):  # Windows may briefly lock the target while a reader has it open
        try:
            os.replace(tmp, path)
            return
        except PermissionError:
            time.sleep(0.05)
    os.replace(tmp, path)


def read_json(path: Path, default: Any = None) -> Any:
    if not path.exists():
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def get_status(job_id: str) -> dict | None:
    return read_json(job_dir(job_id) / "status.json")


def set_status(job_id: str, stage: str, *, progress: int | None = None, error: str | None = None, **extra: Any) -> dict:
    path = job_dir(job_id) / "status.json"
    status = read_json(path, {}) or {}
    status.update(extra)
    status["job_id"] = job_id
    status["stage"] = stage
    status["progress"] = progress if progress is not None else STAGE_PROGRESS.get(stage, status.get("progress", 0))
    status["error"] = error
    status["updated_at"] = time.time()
    write_json(path, status)
    return status


def find_source(job_id: str) -> Path | None:
    for p in job_dir(job_id).glob("source.*"):
        return p
    return None


def delete_job(job_id: str) -> bool:
    d = job_dir(job_id)
    if not d.exists():
        return False
    shutil.rmtree(d, ignore_errors=True)
    return not d.exists()

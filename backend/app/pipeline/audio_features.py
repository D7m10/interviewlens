"""Stage 4 — frame-level loudness (RMS dB) and pitch (pYIN) with librosa.

Frame-level arrays are cached in ``audio_frames.npz`` so that per-answer
aggregation can be recomputed instantly when the user edits segment boundaries.
We report *variability* only (dB / semitone spread) — never emotion.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Callable

import numpy as np

from .vad import Segment, load_wav

log = logging.getLogger(__name__)

PITCH_SR = 8000          # pitch of speech < 400 Hz, so 8 kHz is plenty and ~2x faster
HOP_S = 0.04
CHUNK_S = 60.0


def compute_frames(wav_path: Path, on_progress: Callable[[float], None] | None = None) -> dict[str, np.ndarray]:
    import librosa

    audio, sr = load_wav(wav_path)
    hop = int(sr * HOP_S)
    rms = librosa.feature.rms(y=audio, frame_length=hop * 2, hop_length=hop, center=True)[0]
    rms_db = 20 * np.log10(rms + 1e-6)
    times = np.arange(len(rms_db)) * HOP_S

    y8 = librosa.resample(audio, orig_sr=sr, target_sr=PITCH_SR)
    hop8 = int(PITCH_SR * HOP_S)
    chunk = int(CHUNK_S * PITCH_SR)
    f0_parts: list[np.ndarray] = []
    total = max(1, len(y8))
    for i in range(0, len(y8), chunk):
        seg = y8[i: i + chunk]
        if len(seg) < 512:
            f0_parts.append(np.full(int(np.ceil(len(seg) / hop8)), np.nan))
            continue
        # resolution=0.25 semitone: ~8x faster than the default 0.1 with the same variability estimate
        f0, _vf, _vp = librosa.pyin(seg, fmin=65, fmax=400, sr=PITCH_SR, frame_length=512, hop_length=hop8,
                                    center=True, resolution=0.25)
        # center=True yields len//hop + 1 frames; trim to keep chunks aligned
        f0_parts.append(f0[: int(np.ceil(len(seg) / hop8))])
        if on_progress:
            on_progress(min(1.0, (i + chunk) / total))
    f0_all = np.concatenate(f0_parts) if f0_parts else np.array([])
    n = len(times)
    if len(f0_all) < n:
        f0_all = np.concatenate([f0_all, np.full(n - len(f0_all), np.nan)])
    f0_all = f0_all[:n]
    log.info("audio frames: %d (%.0f s)", n, n * HOP_S)
    return {"times": times, "rms_db": rms_db.astype(np.float32), "f0": f0_all.astype(np.float32)}


def aggregate(frames: dict[str, np.ndarray], start: float, end: float, speech: list[Segment]) -> dict[str, float | None]:
    """Loudness mean/variability and pitch variability inside [start, end], speech frames only."""
    t = frames["times"]
    if len(t) == 0 or end <= start:
        return {"loudness_mean_db": None, "loudness_var": None, "pitch_var": None}
    mask = (t >= start) & (t <= end)
    if speech:
        sp = np.zeros_like(mask)
        for s, e in speech:
            if e > start and s < end:
                sp |= (t >= s) & (t <= e)
        if sp[mask].sum() >= 5:
            mask &= sp
    db = frames["rms_db"][mask]
    f0 = frames["f0"][mask]
    f0 = f0[np.isfinite(f0)]
    out: dict[str, float | None] = {
        "loudness_mean_db": round(float(np.mean(db)), 2) if len(db) else None,
        "loudness_var": round(float(np.std(db)), 2) if len(db) > 1 else None,
        "pitch_var": None,
    }
    if len(f0) >= 10:
        semis = 12 * np.log2(f0 / np.median(f0))
        semis = semis[np.abs(semis) <= 12]  # drop octave errors
        out["pitch_var"] = round(float(np.std(semis)), 2)
    return out


def save_frames(path: Path, frames: dict[str, np.ndarray]) -> None:
    np.savez_compressed(path, **frames)


def load_frames(path: Path) -> dict[str, np.ndarray] | None:
    if not path.exists():
        return None
    with np.load(path) as z:
        return {k: z[k] for k in z.files}

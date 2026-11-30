"""Stage 3a — speech / silence segmentation (Silero VAD) and silence measurements.

``detect_speech`` returns speech segments in seconds. Silero is used when
available; a simple energy-based detector is the fallback (and is what the unit
tests exercise with synthetic tones, since Silero intentionally ignores pure tones).

Pure helpers (``silence_before_answer``, ``pauses_in_range``) take plain lists so
they are easy to unit test and reuse when the user edits segment boundaries.
"""
from __future__ import annotations

import logging
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)

Segment = tuple[float, float]


def load_wav(path: Path) -> tuple[np.ndarray, int]:
    import soundfile as sf

    audio, sr = sf.read(str(path), dtype="float32", always_2d=False)
    if audio.ndim > 1:
        audio = audio.mean(axis=1)
    return audio, sr


def energy_vad(audio: np.ndarray, sr: int, frame_s: float = 0.03, min_speech_s: float = 0.15,
               min_silence_s: float = 0.25) -> list[Segment]:
    """Energy-threshold VAD (fallback + tests). Threshold adapts to the noise floor."""
    hop = max(1, int(sr * frame_s))
    n = len(audio) // hop
    if n == 0:
        return []
    frames = audio[: n * hop].reshape(n, hop)
    rms = np.sqrt((frames ** 2).mean(axis=1) + 1e-12)
    db = 20 * np.log10(rms + 1e-12)
    floor = np.percentile(db, 10)
    peak = np.percentile(db, 95)
    thr = max(floor + 0.35 * (peak - floor), -60.0)
    voiced = db > thr
    segs: list[list[float]] = []
    start = None
    for i, v in enumerate(voiced):
        if v and start is None:
            start = i
        elif not v and start is not None:
            segs.append([start * frame_s, i * frame_s])
            start = None
    if start is not None:
        segs.append([start * frame_s, n * frame_s])
    return _clean(segs, min_speech_s, min_silence_s)


def _clean(segs: list[list[float]], min_speech_s: float, min_silence_s: float) -> list[Segment]:
    merged: list[list[float]] = []
    for s in segs:
        if merged and s[0] - merged[-1][1] < min_silence_s:
            merged[-1][1] = s[1]
        else:
            merged.append(list(s))
    return [(round(a, 3), round(b, 3)) for a, b in merged if b - a >= min_speech_s]


def detect_speech(wav_path: Path) -> tuple[list[Segment], str]:
    """Return (speech segments in seconds, method name)."""
    audio, sr = load_wav(wav_path)
    try:
        import torch
        from silero_vad import get_speech_timestamps, load_silero_vad

        model = load_silero_vad()
        ts = get_speech_timestamps(torch.from_numpy(audio), model, sampling_rate=sr,
                                   min_silence_duration_ms=250, speech_pad_ms=30, return_seconds=True)
        segs = [(float(t["start"]), float(t["end"])) for t in ts]
        log.info("silero vad: %d speech segments", len(segs))
        return segs, "silero"
    except Exception as e:  # pragma: no cover - depends on torch install
        log.warning("silero VAD unavailable (%s); using energy VAD", e)
        return energy_vad(audio, sr), "energy"


def silence_before_answer(question_end: float, first_word_start: float, speech: list[Segment]) -> float:
    """Seconds of silence between the end of the question and the start of the reply.

    Whisper word timestamps can stretch across silences, so we prefer the VAD onset:
    the first speech segment starting at/after the question end (within a tolerance
    window up to slightly after the first answer word). Falls back to word timing.
    """
    tol = 0.15
    onset = first_word_start
    candidates = [s for s, _ in speech if question_end - tol <= s <= first_word_start + 0.5]
    if candidates:
        onset = min(candidates)
    else:
        # If one VAD segment covers the whole gap, there was no real silence.
        for s, e in speech:
            if s < question_end and e >= first_word_start:
                return 0.0
    return round(max(0.0, onset - question_end), 3)


def pauses_in_range(start: float, end: float, speech: list[Segment], min_pause_s: float = 0.7) -> list[Segment]:
    """Silent gaps ≥ ``min_pause_s`` between speech segments inside [start, end]."""
    inside = sorted((max(s, start), min(e, end)) for s, e in speech if e > start and s < end)
    pauses: list[Segment] = []
    for (s1, e1), (s2, _e2) in zip(inside, inside[1:]):
        gap = s2 - e1
        if gap >= min_pause_s:
            pauses.append((round(e1, 3), round(s2, 3)))
    return pauses


def pauses_from_words(words: list[dict], min_pause_s: float = 0.7) -> list[Segment]:
    """Fallback pause detection from word gaps (used when VAD has nothing in range)."""
    out: list[Segment] = []
    for a, b in zip(words, words[1:]):
        if b["s"] - a["e"] >= min_pause_s:
            out.append((a["e"], b["s"]))
    return out

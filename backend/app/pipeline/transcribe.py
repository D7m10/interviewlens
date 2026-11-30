"""Stage 2 — speech-to-text with word timestamps (faster-whisper).

An ``initial_prompt`` full of filler words nudges Whisper to keep "umm", "uh",
"يعني" … instead of cleaning them away, which we need to count them.
Language is auto-detected (Arabic and English both supported).
"""
from __future__ import annotations

import logging
from functools import lru_cache
from pathlib import Path
from typing import Callable

from ..config import get_settings
from .text_utils import mark_segment_breaks

log = logging.getLogger(__name__)

FILLER_PROMPT = "Umm, uh, like, you know, so, hmm. اممم، يعني، آآ، طيب، اه."


@lru_cache(maxsize=1)
def _model():
    from faster_whisper import WhisperModel

    s = get_settings()
    log.info("loading whisper model '%s' (device=%s)", s.whisper_model, s.whisper_device)
    try:
        return WhisperModel(s.whisper_model, device=s.whisper_device, compute_type=s.whisper_compute_type,
                            download_root=str(s.models_dir / "whisper"))
    except Exception:  # e.g. compute type unsupported on this device
        log.warning("falling back to CPU int8 whisper")
        return WhisperModel(s.whisper_model, device="cpu", compute_type="int8",
                            download_root=str(s.models_dir / "whisper"))


def transcribe(audio_path: Path, duration_s: float, on_progress: Callable[[float], None] | None = None,
               language: str | None = None) -> dict:
    """Return ``{"language", "language_probability", "words": [{w, s, e, p}], "segments": [...]}``.

    ``language``: "ar" / "en" to force, None to auto-detect."""
    model = _model()
    segments, info = model.transcribe(
        str(audio_path),
        language=language,
        word_timestamps=True,
        initial_prompt=FILLER_PROMPT,
        vad_filter=True,
        vad_parameters={"min_silence_duration_ms": 500},
        condition_on_previous_text=False,
        beam_size=5,
    )
    words: list[dict] = []
    segs: list[dict] = []
    logprobs: list[float] = []
    for seg in segments:
        segs.append({"s": round(seg.start, 2), "e": round(seg.end, 2), "text": seg.text.strip()})
        logprobs.append(seg.avg_logprob)
        for w in seg.words or []:
            text = w.word.strip()
            if text:
                words.append({"w": text, "s": round(w.start, 3), "e": round(w.end, 3), "p": round(w.probability, 3)})
        if on_progress and duration_s > 0:
            on_progress(min(1.0, seg.end / duration_s))
    mark_segment_breaks(words, segs)
    mean_prob = sum(w["p"] for w in words) / len(words) if words else 0.0
    log.info("transcribed %d words, language=%s (%.2f)", len(words), info.language, info.language_probability)
    return {
        "language": info.language,
        "language_probability": round(float(info.language_probability), 3),
        "mean_word_probability": round(mean_prob, 3),
        "mean_avg_logprob": round(sum(logprobs) / len(logprobs), 3) if logprobs else None,
        "words": words,
        "segments": segs,
    }

"""Pipeline orchestration for one job (runs in a FastAPI BackgroundTask or from scripts).

Expensive stages (transcription, VAD, frame-level audio/video features) are cached
in the job folder; ``recompute`` re-runs only the per-answer analysis, change
detection and report assembly after the user edits segment boundaries.
"""
from __future__ import annotations

import logging
import traceback
from pathlib import Path

from .. import storage
from ..config import get_settings
from ..llm import gemini
from . import answer_analysis, audio_features, extract, segment, transcribe, vad, video_features
from .report import build_report

log = logging.getLogger(__name__)


def _stage(job_id: str, stage: str, progress: int | None = None) -> None:
    log.info("[%s] stage=%s progress=%s", job_id[:8], stage, progress)
    storage.set_status(job_id, stage, progress=progress)


def run_job(job_id: str) -> None:
    try:
        _run(job_id)
    except extract.MediaError as e:
        log.warning("[%s] media error: %s", job_id[:8], e)
        storage.set_status(job_id, "error", error=str(e))
    except Exception as e:  # pragma: no cover - surfaced to the UI
        log.error("[%s] pipeline failed: %s\n%s", job_id[:8], e, traceback.format_exc())
        storage.set_status(job_id, "error", error=f"Processing failed: {e}")


def _run(job_id: str) -> None:
    d = storage.job_dir(job_id)
    src = storage.find_source(job_id)
    if src is None:
        raise extract.MediaError("Uploaded file not found.")

    _stage(job_id, "extracting_audio")
    info = extract.probe(src)
    has_video = info.has_video and src.suffix.lower() in extract.VIDEO_EXTENSIONS
    media = {"duration_s": round(info.duration_s, 2), "has_video": has_video, "width": info.width, "height": info.height}
    storage.write_json(d / "media.json", media)
    wav = extract.extract_audio(src, d / "audio.wav")

    _stage(job_id, "transcribing")
    tr = transcribe.transcribe(wav, info.duration_s,
                               on_progress=lambda f: storage.set_status(job_id, "transcribing", progress=15 + int(35 * f)))
    storage.write_json(d / "transcript.json", tr)

    _stage(job_id, "segmenting")
    speech, method = vad.detect_speech(wav)
    storage.write_json(d / "vad.json", {"method": method, "speech": speech})
    segs, seg_source = segment.split(tr["words"])
    storage.write_json(d / "segments.json", {"source": seg_source, "segments": segs})

    _stage(job_id, "audio_analysis")
    frames = audio_features.compute_frames(
        wav, on_progress=lambda f: storage.set_status(job_id, "audio_analysis", progress=58 + int(8 * f)))
    audio_features.save_frames(d / "audio_frames.npz", frames)

    _stage(job_id, "video_analysis")
    if has_video:
        try:
            vf = video_features.compute_frames(
                src, on_progress=lambda f: storage.set_status(job_id, "video_analysis", progress=66 + int(19 * f)))
            if vf is not None:
                video_features.save_frames(d / "video_frames.npz", vf)
        except Exception as e:
            log.warning("[%s] video analysis skipped: %s", job_id[:8], e)

    analyze_and_report(job_id, segs, seg_source)


def analyze_and_report(job_id: str, segs: list[dict], seg_source: str) -> dict:
    """Per-answer metrics + content flags + change detection + report. Uses cached frames."""
    s = get_settings()
    d = storage.job_dir(job_id)
    media = storage.read_json(d / "media.json", {})
    tr = storage.read_json(d / "transcript.json", {"words": []})
    speech = [tuple(x) for x in storage.read_json(d / "vad.json", {}).get("speech", [])]
    aframes = audio_features.load_frames(d / "audio_frames.npz")
    vframes = video_features.load_frames(d / "video_frames.npz")
    words = tr.get("words", [])

    _stage(job_id, "answer_analysis")
    metrics, items = [], []
    for seg in segs:
        if not seg.get("question_text"):
            seg["question_text"] = answer_analysis.text_between(words, seg["q_start"], seg["q_end"])
            seg["question_title"] = seg.get("question_title") or seg["question_text"]
        m = answer_analysis.compute_metrics(seg, words, speech, aframes, vframes)
        metrics.append(m)
        items.append({"index": seg["index"], "question": seg["question_text"],
                      "answer": answer_analysis.text_between(words, seg["a_start"], seg["a_end"]), "metrics": m})
    content, content_source = answer_analysis.content_flags(items)
    storage.write_json(d / "content.json", {"source": content_source, "items": content})

    _stage(job_id, "change_detection")
    source = "gemini" if "gemini" in (seg_source, content_source) else "heuristic"
    report = build_report(job_id=job_id, media=media, transcript=tr, segments=segs, metrics=metrics,
                          content=content, source=source, z_threshold=s.z_threshold,
                          video_tracked=vframes is not None, llm_configured=gemini.available())
    report["media_url"] = f"/api/jobs/{job_id}/media"
    status = storage.get_status(job_id) or {}
    report["filename"] = status.get("filename")
    storage.write_json(d / "report.json", report)
    _stage(job_id, "done")
    return report


def recompute(job_id: str, segs: list[dict]) -> None:
    """Re-run analysis with user-edited (already sanitized) segments, without re-transcribing."""
    try:
        storage.write_json(storage.job_dir(job_id) / "segments.json", {"source": "user", "segments": segs})
        analyze_and_report(job_id, segs, "user")
    except Exception as e:
        log.error("[%s] recompute failed: %s\n%s", job_id[:8], e, traceback.format_exc())
        storage.set_status(job_id, "error", error=f"Recompute failed: {e}")


def run_file(path: Path) -> dict:
    """Run the full pipeline synchronously on a local file (used by scripts/precompute_demo.py)."""
    import shutil

    job_id = storage.new_job_id()
    d = storage.job_dir(job_id)
    d.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, d / f"source{path.suffix.lower()}")
    storage.set_status(job_id, "queued", filename=path.name)
    _run(job_id)
    return storage.read_json(d / "report.json")

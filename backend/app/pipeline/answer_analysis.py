"""Stage 6 — per-answer metrics and content flags.

Metrics (timing, fillers, loudness/pitch variability, movement indicators) are
computed from cached frame-level data, so they can be recomputed quickly when
the user edits segment boundaries.

Content flags come from Gemini when available; otherwise from an offline
heuristic using multilingual sentence embeddings (relevance) + simple rules.
"""
from __future__ import annotations

import logging
import re
from functools import lru_cache

import numpy as np

from ..config import get_settings
from ..llm import gemini
from . import audio_features, video_features
from .text_utils import count_fillers, tokens
from .vad import Segment, pauses_from_words, pauses_in_range, silence_before_answer

log = logging.getLogger(__name__)

EXAMPLE_MARKERS = [
    "for example", "for instance", "one time", "when i was", "in my last", "in my previous", "at my previous",
    "i remember", "there was a time", "once", "e.g", "such as", "in my internship", "during my",
    "مثلا", "مثلاً", "مره", "مرة", "لما كنت", "في تجربتي", "على سبيل المثال", "اتذكر", "في مشروع", "خلال",
]
STRUCTURE_MARKERS = [
    "first", "firstly", "second", "secondly", "then", "finally", "lastly", "to summarize", "in summary", "as a result",
    "اولا", "ثانيا", "ثالثا", "ثم", "بعدين", "اخيرا", "في النهايه", "النتيجه", "بالتالي",
]
TYPE_KEYWORDS = {
    "technical": ["project", "code", "coding", "system", "algorithm", "design", "technology", "technical", "database",
                  "architecture", "stack", "framework", "bug", "api", "data",
                  "مشروع", "تقني", "تقنيه", "برمجه", "نظام", "تصميم", "خوارزميه", "قاعده بيانات", "كود", "تقنيات"],
    "behavioral": ["a time", "time when", "situation", "handle", "handled", "conflict", "failure", "failed", "pressure",
                   "deadline", "challenge", "mistake", "disagree", "worked in a team",
                   "موقف", "تعاملت", "تتعامل", "ضغط", "فشل", "مشكله", "تحدي", "خطا", "خلاف"],
    "personal": ["yourself", "weakness", "strength", "why do you want", "why should we", "join", "goals", "five years",
                 "hobbies", "motivat",
                 "نفسك", "ضعف", "قوه", "اهدافك", "لماذا تريد", "ليش تبي", "طموح", "عرفنا", "تنضم"],
}
TYPE_ORDER = ("behavioral", "personal", "technical")


def answer_words(words: list[dict], a_start: float, a_end: float) -> list[dict]:
    """Words whose midpoint falls inside the answer window."""
    return [w for w in words if a_start - 0.05 <= (w["s"] + w["e"]) / 2 <= a_end + 0.05]


def compute_metrics(seg: dict, words: list[dict], speech: list[Segment],
                    audio_frames: dict | None, video_frames: dict | None) -> dict:
    s = get_settings()
    aw = answer_words(words, seg["a_start"], seg["a_end"])
    m: dict = {}
    if aw:
        first, last = aw[0]["s"], aw[-1]["e"]
    else:
        first, last = seg["a_start"], seg["a_end"]
    m["word_count"] = len(aw)
    m["silence_before_s"] = silence_before_answer(seg["q_end"], first, speech)
    onset = seg["q_end"] + m["silence_before_s"] if speech else first
    onset = min(onset, first)
    duration = max(0.1, last - onset)
    m["answer_duration_s"] = round(duration, 2)

    pauses = pauses_in_range(onset, last, speech, s.pause_min_s) if speech else []
    if not pauses and not speech:
        pauses = pauses_from_words(aw, s.pause_min_s)
    pause_total = sum(e - b for b, e in pauses)
    m["pause_count"] = len(pauses)
    m["pause_total_s"] = round(pause_total, 2)
    m["pauses_per_min"] = round(len(pauses) / (duration / 60), 2)
    m["longest_pause"] = max(pauses, key=lambda p: p[1] - p[0]) if pauses else None

    speaking = max(1.0, duration - pause_total)
    m["speech_rate_wpm"] = round(len(aw) / (speaking / 60), 1) if aw else None

    fill_count, hits = count_fillers([w["w"] for w in aw], s.fillers_en + s.fillers_ar)
    m["filler_count"] = fill_count
    m["fillers_per_100_words"] = round(100 * fill_count / len(aw), 2) if aw else None
    m["filler_times"] = [aw[i]["s"] for i in hits]

    if audio_frames is not None:
        m.update(audio_features.aggregate(audio_frames, onset, last, speech))
    else:
        m.update({"loudness_mean_db": None, "loudness_var": None, "pitch_var": None})
    m.update(video_features.aggregate(video_frames, onset, last))
    m["answer_onset_s"] = round(onset, 2)
    m["mean_word_prob"] = round(float(np.mean([w.get("p", 1.0) for w in aw])), 3) if aw else None
    return m


def densest_cluster_start(times: list[float], window_s: float = 10.0) -> float | None:
    """Start time of the window containing the most events (e.g. filler cluster)."""
    if not times:
        return None
    times = sorted(times)
    best, best_t, j = 0, times[0], 0
    for i, t in enumerate(times):
        while times[j] < t - window_s:
            j += 1
        if i - j + 1 > best:
            best, best_t = i - j + 1, times[j]
    return best_t


# ---------------------------------------------------------------- content flags

@lru_cache(maxsize=1)
def _embedder():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2",
                               cache_folder=str(get_settings().models_dir / "sentence-transformers"))


def relevance(question: str, answer: str) -> float:
    """Cosine similarity between question and answer (embedding model; token overlap fallback)."""
    if not question.strip() or not answer.strip():
        return 0.0
    try:
        model = _embedder()
        q, a = model.encode([question, answer[:2000]], normalize_embeddings=True)
        return float(np.dot(q, a))
    except Exception as e:  # offline / model not downloadable
        log.warning("embedding model unavailable (%s); using token overlap", e)
        qt, at = set(tokens(question)), set(tokens(answer))
        return len(qt & at) / max(1, len(qt))


def _contains_any(text: str, markers: list[str]) -> bool:
    t = " " + " ".join(tokens(text)) + " "
    return any((" " + " ".join(tokens(m)) + " ") in t for m in markers if tokens(m))


def classify_question(question: str) -> str:
    q = " ".join(tokens(question))
    for qtype in TYPE_ORDER:
        if any(" ".join(tokens(k)) in q for k in TYPE_KEYWORDS[qtype]):
            return qtype
    return "other"


def _first_sentence(answer: str, max_words: int = 22) -> str:
    parts = re.split(r"(?<=[.!?؟])\s+", answer.strip())
    first = next((p for p in parts if len(p.split()) >= 4), parts[0] if parts else "")
    w = first.split()
    return " ".join(w[:max_words]) + (" …" if len(w) > max_words else "")


def heuristic_flags(question: str, answer: str, metrics: dict) -> dict:
    rel = relevance(question, answer)
    wc = metrics.get("word_count") or 0
    # Question↔answer cosine similarity with multilingual MiniLM is typically 0.2–0.6 for on-topic replies.
    if wc < 5:
        answered = "no"
    elif rel >= 0.22:
        answered = "yes"
    elif rel >= 0.12:
        answered = "partial"
    else:
        answered = "no" if wc < 25 else "partial"
    has_example = _contains_any(answer, EXAMPLE_MARKERS)
    dur = metrics.get("answer_duration_s") or 0
    length = "too_short" if wc < 25 or dur < 10 else "too_long" if wc > 320 or dur > 210 else "ok"
    fpw = metrics.get("fillers_per_100_words") or 0
    ppm = metrics.get("pauses_per_min") or 0
    toks = tokens(answer)
    restarts = sum(1 for a, b in zip(toks, toks[1:]) if a == b and len(a) > 1)
    # Sentence-boundary pauses are normal, so pauses alone only count when they are very frequent.
    if fpw > 8 or restarts >= 3 or ppm > 16 or (ppm > 10 and fpw > 4):
        org = "fragmented"
    elif _contains_any(answer, STRUCTURE_MARKERS) and fpw <= 5:
        org = "organized"
    elif fpw <= 3 and ppm <= 10 and wc >= 25:
        org = "organized"
    else:
        org = "somewhat"
    return {
        "answered": answered,
        "off_topic": rel < 0.08 and wc >= 25,
        "has_example": has_example,
        "length_label": length,
        "organization": org,
        "question_type": classify_question(question),
        "evidence_quote": _first_sentence(answer),
        "relevance": round(rel, 3),
    }


def content_flags(items: list[dict]) -> tuple[list[dict], str]:
    """items: [{index, question, answer, metrics}] → (flags list aligned with items, source)."""
    if not items:
        return [], "heuristic"
    if gemini.available():
        try:
            out = gemini.analyze_answers([
                {"index": it["index"], "question": it["question"], "answer": it["answer"],
                 "word_count": it["metrics"].get("word_count", 0), "duration_s": it["metrics"].get("answer_duration_s", 0)}
                for it in items
            ])
            by_idx = {f.index: f.model_dump() for f in out.items}
            if all(it["index"] in by_idx for it in items):
                return [by_idx[it["index"]] for it in items], "gemini"
            log.warning("gemini analysis missing items; using heuristic")
        except gemini.LLMUnavailable as e:
            log.warning("gemini analysis unavailable, using heuristic: %s", e)
    return [heuristic_flags(it["question"], it["answer"], it["metrics"]) for it in items], "heuristic"


def text_between(words: list[dict], start: float, end: float) -> str:
    return " ".join(w["w"] for w in answer_words(words, start, end))

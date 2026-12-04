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

import numpy as np

from ..config import get_settings
from ..llm import gemini
from . import audio_features, video_features
from . import embeddings
from .text_utils import build_sentences, count_fillers, tokens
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

def relevance(question: str, answer: str) -> float:
    """Cosine similarity between question and answer (embedding model; token overlap fallback)."""
    if not question.strip() or not answer.strip():
        return 0.0
    vecs = embeddings.embed([question, answer])
    if vecs is not None:
        return float(np.dot(vecs[0], vecs[1]))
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


# ---------------------------------------------------------------- expected points (company flow)

POINT_EXAMPLE_HINTS = ["situation", "example", "specific", "a time", "instance", "story", "experience",
                       "موقف", "مثال", "محدد", "تجربه", "قصه", "مره"]
POINT_RESULT_HINTS = ["result", "outcome", "impact", "resolved", "lesson", "learned", "ended",
                      "النتيجه", "نتيجه", "اثر", "تعلم", "انتهي"]
RESULT_MARKERS = ["as a result", "the result", "in the end", "finally", "eventually", "so the customer", "it worked",
                  "resolved", "solved", "we fixed", "i learned", "outcome", "afterwards",
                  "النتيجه", "في النهايه", "بالنهايه", "بالتالي", "انحلت", "حليت", "تعلمت", "نجحت"]
ACTION_HINTS = ["what they did", "action", "steps", "how they", "handled", "approach", "ما فعله", "الاجراء", "الخطوات", "تصرف"]
ACTION_RE = re.compile(r"\b(i|we)\s+(\w+ed|made|took|told|gave|went|spoke|wrote|built|led|found|did|kept|chose|set)\b"
                       r"|(قمت|عملت|اتصلت|شرحت|اعتذرت|حليت|بنيت|قررت|كلمت|تواصلت|سويت)")


def _has_hint(text: str, hints: list[str]) -> bool:
    """Substring match on normalized text, so inflected Arabic forms (موقفًا → موقفا) still match "موقف"."""
    t = " ".join(tokens(text))
    return any(" ".join(tokens(h)) in t for h in hints if tokens(h))


def answer_sentences(words: list[dict], a_start: float, a_end: float) -> list[dict]:
    return build_sentences(answer_words(words, a_start, a_end))


def _sim_matrix(points: list[str], sents: list[str]) -> np.ndarray:
    vecs = embeddings.embed(points + sents)
    if vecs is not None:
        return vecs[: len(points)] @ vecs[len(points):].T
    from .align import content_tokens

    out = np.zeros((len(points), len(sents)))
    for i, p in enumerate(points):
        pt = content_tokens(p)
        for j, s in enumerate(sents):
            out[i, j] = len(pt & content_tokens(s)) / len(pt) if pt else 0.0
    return out


def point_coverage(points: list[str], sents: list[dict], has_example: bool) -> list[dict]:
    """Offline coverage of expected points: best-matching answer sentence (embeddings or word overlap)
    plus intent rules for "specific situation" (needs an example marker) and "result" points."""
    if not points:
        return []
    texts = [s["text"] for s in sents]
    S = _sim_matrix(points, texts) if texts else np.zeros((len(points), 0))
    emb = embeddings.embed(["x"]) is not None
    # MiniLM cosine between a short rubric phrase ("Mentions …") and a spoken sentence that covers it is usually
    # 0.35–0.6; unrelated sentences stay below ~0.3 (measured on eval/ — see eval/results/before_after.md).
    hi, lo = (0.40, 0.30) if emb else (0.6, 0.3)
    out = []
    for i, p in enumerate(points):
        j = int(np.argmax(S[i])) if texts else -1
        score = float(S[i, j]) if j >= 0 else 0.0
        status = "covered" if score >= hi else "partial" if score >= lo else "not_covered"
        if _has_hint(p, POINT_EXAMPLE_HINTS):
            hit = next((k for k, t in enumerate(texts) if _contains_any(t, EXAMPLE_MARKERS)), None)
            if has_example and hit is not None:
                status, j = "covered", hit
            else:
                status = "not_covered"
        elif _has_hint(p, POINT_RESULT_HINTS):
            hit = next((k for k, t in enumerate(texts) if _contains_any(t, RESULT_MARKERS)), None)
            if hit is not None:  # an explicit outcome statement ("as a result", "في النهاية") covers a result point
                status, j = "covered", hit
            elif status == "covered":
                status = "partial"
        elif _has_hint(p, ACTION_HINTS):
            hits = [k for k, t in enumerate(texts) if ACTION_RE.search(" ".join(tokens(t)))]
            if hits and status != "covered":
                # an action sentence that also overlaps the point's topic counts as covered
                k = max(hits, key=lambda x: S[i, x])
                status, j = ("covered" if S[i, k] >= lo else "partial"), k
        has_ev = status != "not_covered" and j >= 0
        out.append({"point": p, "status": status, "score": round(score, 3),
                    "quote": _first_sentence(texts[j], 25) if has_ev else "",
                    "time_s": round(sents[j]["s"], 2) if has_ev else None})
    return out


def _fallback_summary(sents: list[dict], wc: int, dur: float) -> str:
    if not sents:
        return ""
    lead = " ".join(s["text"] for s in sents[:2])
    w = lead.split()
    return " ".join(w[:40]) + (" …" if len(w) > 40 else "")


def no_answer_content(question: dict | None) -> dict:
    """Content for a question followed directly by the next one: explicitly 'no answer detected', nothing analyzed."""
    return {"answered": None, "no_answer_detected": True, "off_topic": False, "has_example": None,
            "length_label": None, "organization": None,
            "question_type": (question or {}).get("type") or "other", "summary": "", "summary_source": "none",
            "evidence_quote": "",
            "points": [{"point": p, "status": "not_covered", "quote": "", "time_s": None}
                       for p in (question or {}).get("expected_points", [])]}


def evaluate(items: list[dict], context: dict) -> tuple[list[dict], str]:
    """Company flow. items: [{index, question, question_type, expected_points, answer, sentences, metrics}].

    Returns content dicts (same keys as ``heuristic_flags`` + summary, points) and the source.
    """
    if not items:
        return [], "heuristic"
    if gemini.available():
        try:
            out = gemini.evaluate_answers([
                {"index": it["index"], "question": it["question"], "question_type": it.get("question_type") or "other",
                 "expected_points": it.get("expected_points") or [], "sentences": it["sentences"],
                 "word_count": it["metrics"].get("word_count", 0), "duration_s": it["metrics"].get("answer_duration_s", 0)}
                for it in items], context)
            by_idx = {e.index: e for e in out.items}
            if all(it["index"] in by_idx for it in items):
                results = []
                for it in items:
                    e = by_idx[it["index"]]
                    pts_by = {p.point_index: p for p in e.points}
                    points = []
                    for k, p in enumerate(it.get("expected_points") or []):
                        pc = pts_by.get(k)
                        sent = it["sentences"][pc.evidence_sentence] if pc and 0 <= pc.evidence_sentence < len(it["sentences"]) else None
                        status = pc.status if pc else "not_covered"
                        points.append({"point": p, "status": status, "quote": (pc.quote if pc else "") if status != "not_covered" else "",
                                       "time_s": round(sent["s"], 2) if sent and status != "not_covered" else None})
                    d = e.model_dump(exclude={"points", "index"})
                    d.update({"question_type": it.get("question_type") or classify_question(it["question"]),
                              "points": points, "summary_source": "gemini"})
                    results.append(d)
                return results, "gemini"
            log.warning("gemini evaluation missing items; using heuristic")
        except gemini.LLMUnavailable as e:
            log.warning("gemini evaluation unavailable, using heuristic: %s", e)
    results = []
    for it in items:
        c = heuristic_flags(it["question"], it["answer"], it["metrics"])
        if it.get("question_type") and it["question_type"] != "other":
            c["question_type"] = it["question_type"]
        c["points"] = point_coverage(it.get("expected_points") or [], it["sentences"], c["has_example"])
        c["summary"] = _fallback_summary(it["sentences"], c.get("word_count", 0), 0)
        c["summary_source"] = "excerpt"
        results.append(c)
    return results, "heuristic"

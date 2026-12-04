"""Stage 3b — split the transcript into interviewer question / candidate answer pairs.

Primary: Gemini (``llm.gemini.segment_qa``). Fallback (no key / API error): a
heuristic that marks sentences ending with "?"/"؟" or starting with a question
word (Arabic/English), using pauses to reject rhetorical questions mid-answer.
Consecutive question sentences are merged; the answer runs until the next question.
"""
from __future__ import annotations

import logging

from ..llm import gemini
from .text_utils import build_sentences, normalize_token

log = logging.getLogger(__name__)

Q_STARTERS_EN = [
    "what", "why", "how", "when", "where", "who", "which", "whats", "hows",
    "can you", "could you", "would you", "will you", "do you", "did you", "are you", "have you", "were you",
    "is there", "tell me", "tell us", "describe", "explain", "walk me", "walk us", "introduce", "give me",
    "share", "talk about", "imagine", "suppose",
]
Q_STARTERS_AR = [
    "ما", "ماذا", "لماذا", "ليش", "ليه", "كيف", "متى", "اين", "وين", "من", "هل", "كم", "اي", "ايش", "شو", "وش",
    "حدثني", "حدثنا", "كلمني", "كلمنا", "احكي", "احكيلي", "اخبرني", "عرف", "عرفنا", "صف", "اشرح", "قول", "تكلم",
]
LEADING_NOISE = {"so", "ok", "okay", "alright", "and", "now", "great", "good", "well", "next", "then",
                 "طيب", "تمام", "حسنا", "و", "اذن", "ممتاز", "جميل", "شكرا"}


def _starts_with_question_word(text: str) -> bool:
    toks = [normalize_token(t) for t in text.split()]
    toks = [t for t in toks if t]
    while toks and toks[0] in LEADING_NOISE:
        toks = toks[1:]
    if not toks:
        return False
    joined2 = " ".join(toks[:2])
    for q in Q_STARTERS_EN:
        if (" " in q and joined2 == q) or toks[0] == q:
            return True
    first = toks[0]
    if first.startswith("و") and len(first) > 2:  # "وكيف", "وماذا"
        first = first[1:]
    return first in Q_STARTERS_AR


def is_question_sentence(sent: dict, prev_is_question: bool) -> bool:
    n_words = len(sent["text"].split())
    q_mark = sent.get("is_q_mark", False)
    starter = _starts_with_question_word(sent["text"])
    if q_mark and n_words >= 3:
        # Short "?" right after speech mid-answer is likely rhetorical ("why? because...")
        return prev_is_question or sent["gap_before"] >= 0.3 or starter or n_words >= 5
    if starter and n_words >= 4 and (sent["gap_before"] >= 0.6 or prev_is_question or sent["id"] == 0):
        return True
    return False


def heuristic_split(sentences: list[dict]) -> list[dict]:
    flags: list[bool] = []
    for s in sentences:
        flags.append(is_question_sentence(s, bool(flags and flags[-1])))
    segments: list[dict] = []
    i = 0
    while i < len(sentences):
        if not flags[i]:
            i += 1
            continue
        q0 = i
        while i + 1 < len(sentences) and flags[i + 1]:
            i += 1
        q1 = i
        a0 = i + 1
        j = a0
        while j < len(sentences) and not flags[j]:
            j += 1
        a1 = j - 1
        if a0 <= a1:
            segments.append(_make_segment(sentences, q0, q1, a0, a1))
        i = j
    for k, seg in enumerate(segments):
        seg["index"] = k
    log.info("heuristic split: %d Q/A pairs", len(segments))
    return segments


def _make_segment(sentences: list[dict], q0: int, q1: int, a0: int, a1: int, title: str | None = None) -> dict:
    qtext = " ".join(sentences[k]["text"] for k in range(q0, q1 + 1))
    return {
        "index": 0,
        "question_text": qtext,
        "question_title": title or qtext,
        "q_start": sentences[q0]["s"],
        "q_end": sentences[q1]["e"],
        "a_start": sentences[a0]["s"],
        "a_end": sentences[a1]["e"],
    }


def split(words: list[dict]) -> tuple[list[dict], str]:
    """Return (segments, source) where source is "gemini" or "heuristic"."""
    sentences = build_sentences(words)
    if not sentences:
        return [], "heuristic"
    if gemini.available():
        try:
            out = gemini.segment_qa(sentences)
            segs = [_make_segment(sentences, p.question_first_sentence, p.question_last_sentence,
                                  p.answer_first_sentence, p.answer_last_sentence, p.question_summary)
                    for p in out.pairs]
            for k, s in enumerate(segs):
                s["index"] = k
            log.info("gemini split: %d Q/A pairs", len(segs))
            return segs, "gemini"
        except gemini.LLMUnavailable as e:
            log.warning("gemini segmentation unavailable, using heuristic: %s", e)
    return heuristic_split(sentences), "heuristic"


def sanitize_user_segments(raw: list[dict], duration_s: float) -> list[dict]:
    """Validate segments edited by the user (sorted, non-overlapping, inside the recording)."""
    out = []
    for r in raw:
        q_start, q_end = float(r["q_start"]), float(r["q_end"])
        a_start, a_end = float(r["a_start"]), float(r["a_end"])
        if not (0 <= q_start <= q_end <= a_start <= a_end <= duration_s + 1):  # a_start == a_end: no answer
            raise ValueError(f"invalid boundaries for question '{r.get('question_text', '')[:40]}'")
        qt = str(r.get("question_text") or "").strip()
        qid = r.get("question_id") or None
        out.append({"index": 0, "question_text": qt, "question_title": str(r.get("question_title") or qt),
                    "question_id": str(qid) if qid else None,
                    "q_start": q_start, "q_end": q_end, "a_start": a_start, "a_end": a_end})
    out.sort(key=lambda s: s["q_start"])
    ids = [s["question_id"] for s in out if s["question_id"]]
    if len(ids) != len(set(ids)):
        raise ValueError("the same entered question is placed twice")
    for a, b in zip(out, out[1:]):
        if b["q_start"] < a["a_end"] - 0.01:
            raise ValueError("segments overlap")
    for k, s in enumerate(out):
        s["index"] = k
    return out

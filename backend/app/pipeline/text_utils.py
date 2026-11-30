"""Text helpers shared by segmentation and analysis: normalization (Arabic/English),
sentence building from timed words, and filler-word counting."""
from __future__ import annotations

import re
from typing import Iterable

_AR_DIACRITICS = re.compile(r"[ؐ-ًؚ-ٰٟۖ-ۭ]")
_PUNCT = re.compile(r"[^\w\s؀-ۿ']+|[،؛؟٪-٭۔]+", re.UNICODE)
_SENT_END = re.compile(r"[.?!؟…]+[\"')\]]*$")
_QMARK = re.compile(r"[?؟]\s*[\"')\]]*$")

# Elongated / hesitation sounds that Whisper may spell in many ways.
_FILLER_PATTERNS = [
    re.compile(r"^u+h+m*$"), re.compile(r"^u+m+$"), re.compile(r"^h+m+$"), re.compile(r"^e+r+m*$"),
    re.compile(r"^a+h+$"), re.compile(r"^m{2,}$"),
    re.compile(r"^ا+م{2,}$"), re.compile(r"^ا{2,}م*$"), re.compile(r"^م{2,}$"), re.compile(r"^ا+ه+$"),
]
# "like" is only a filler when it is not a verb ("I like Python").
_LIKE_VERB_PREV = {"i", "you", "we", "they", "would", "dont", "didnt", "really", "also", "d", "to", "might", "will"}


def normalize_ar(text: str) -> str:
    text = _AR_DIACRITICS.sub("", text).replace("ـ", "")
    text = re.sub("[أإآٱ]", "ا", text)
    return text.replace("ة", "ه").replace("ى", "ي")


def normalize_token(token: str) -> str:
    t = normalize_ar(token.lower().replace("’", "'"))
    t = _PUNCT.sub("", t).replace("'", "").replace("_", "")
    return t.strip()


def tokens(text: str) -> list[str]:
    return [t for t in (normalize_token(x) for x in text.split()) if t]


def count_fillers(words: Iterable[str], fillers: Iterable[str]) -> tuple[int, list[int]]:
    """Count filler words/phrases. Returns (count, indices of the first token of each filler).

    ``fillers`` may contain multi-word phrases ("you know"); matching is greedy, longest first.
    """
    toks = [normalize_token(w) for w in words]
    phrases = sorted({tuple(tokens(f)) for f in fillers if tokens(f)}, key=len, reverse=True)
    count, hits, i = 0, [], 0
    while i < len(toks):
        tok = toks[i]
        if not tok:
            i += 1
            continue
        matched = 0
        for ph in phrases:
            n = len(ph)
            if tuple(toks[i:i + n]) == ph:
                if ph == ("like",) and i > 0 and toks[i - 1] in _LIKE_VERB_PREV:
                    continue
                matched = n
                break
        if not matched and any(p.match(tok) for p in _FILLER_PATTERNS):
            matched = 1
        if matched:
            count += 1
            hits.append(i)
            i += matched
        else:
            i += 1
    return count, hits


def mark_segment_breaks(words: list[dict], segments: list[dict] | None) -> list[dict]:
    """Flag (``sb``) the first word of every Whisper segment, in place.

    Whisper often drops punctuation (especially in Arabic), but its segments usually end at a change of
    speaker; using them as sentence breaks keeps an answer and the next question apart. Idempotent."""
    if not words or not segments:
        return words
    starts = sorted(s["s"] for s in segments)
    k = 0
    for i, w in enumerate(words):
        while k < len(starts) and starts[k] <= w["s"] + 0.02:
            if i > 0 and abs(starts[k] - w["s"]) <= 0.3:
                w["sb"] = True
            k += 1
    return words


def build_sentences(words: list[dict], max_gap_s: float = 1.0) -> list[dict]:
    """Group timed words into sentences: split at end punctuation, gaps ≥ ``max_gap_s`` or a Whisper
    segment start (``sb`` flag, see ``mark_segment_breaks``).

    Returns ``[{id, s, e, text, w0, w1, gap_before, is_q_mark}]`` where w0..w1 are word indices (inclusive).
    """
    sents: list[dict] = []
    cur: list[int] = []

    def flush() -> None:
        if not cur:
            return
        w0, w1 = cur[0], cur[-1]
        text = " ".join(words[k]["w"] for k in cur).strip()
        gap = words[w0]["s"] - words[w0 - 1]["e"] if w0 > 0 else words[w0]["s"]
        sents.append({"id": len(sents), "s": words[w0]["s"], "e": words[w1]["e"], "text": text,
                      "w0": w0, "w1": w1, "gap_before": round(max(0.0, gap), 3),
                      "is_q_mark": bool(_QMARK.search(text))})
        cur.clear()

    for i, w in enumerate(words):
        if cur and (w.get("sb") or w["s"] - words[cur[-1]]["e"] >= max_gap_s):
            flush()
        cur.append(i)
        if _SENT_END.search(w["w"]):
            flush()
    flush()
    return sents


def mmss(t: float) -> str:
    t = max(0, int(round(t)))
    return f"{t // 60:02d}:{t % 60:02d}"

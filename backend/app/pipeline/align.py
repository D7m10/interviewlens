"""Locate the questions the company entered inside the recording.

1. Score every (entered question, transcript sentence) pair with fuzzy text
   similarity and multilingual embeddings, plus a bonus for sentences that look
   like questions ("?", question words, pause before).
2. Order-constrained alignment (dynamic programming, like sequence alignment):
   entered questions keep their order; a question whose best score is below the
   threshold is "not detected" (the evaluator can place it manually).
3. Question-like sentences that were not matched become "additional questions".
4. Answers run from the end of each question block to the next question block.
5. If a Gemini key exists, Gemini confirms/repairs the alignment (validated; on
   any problem the local alignment is kept).
"""
from __future__ import annotations

import difflib
import logging

import numpy as np

from ..llm import gemini
from . import embeddings
from .segment import is_question_sentence
from .text_utils import build_sentences, tokens

log = logging.getLogger(__name__)

MATCH_THRESHOLD = 0.45

_STOP = {"the", "a", "an", "you", "your", "to", "of", "and", "in", "on", "for", "is", "are", "do", "did", "me", "us",
         "about", "what", "how", "why", "can", "could", "tell", "please", "with", "that", "this", "it", "i", "we",
         "من", "في", "على", "عن", "الى", "ما", "هل", "كيف", "لماذا", "انت", "انك", "هو", "هي", "مع", "او", "و"}


def content_tokens(text: str) -> set[str]:
    return {t for t in tokens(text) if t not in _STOP and len(t) > 1}


def text_similarity(a: str, b: str) -> float:
    """max(word-level fuzzy ratio, share of a's content words found in b, near-verbatim character ratio)."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    word_ratio = difflib.SequenceMatcher(None, ta, tb).ratio()
    char_ratio = difflib.SequenceMatcher(None, " ".join(ta), " ".join(tb)).ratio()
    ca, cb = content_tokens(a), content_tokens(b)
    overlap = len(ca & cb) / len(ca) if ca else 0.0
    # character similarity only counts when nearly verbatim (it is noisy for unrelated text)
    return max(word_ratio, overlap, char_ratio if char_ratio >= 0.8 else 0.0)


def score_matrix(questions: list[str], sentences: list[dict], use_embeddings: bool = True) -> np.ndarray:
    n, m = len(questions), len(sentences)
    fuzzy = np.array([[text_similarity(q, s["text"]) for s in sentences] for q in questions]).reshape(n, m)
    S = fuzzy
    if use_embeddings and n and m:
        vecs = embeddings.embed(questions + [s["text"] for s in sentences])
        if vecs is not None:
            emb = vecs[:n] @ vecs[n:].T
            S = np.maximum(fuzzy, 0.5 * fuzzy + 0.5 * emb)
    qlike = np.array([0.0] * m)
    prev = False
    for j, s in enumerate(sentences):
        f = is_question_sentence(s, prev)
        qlike[j] = 0.12 if f else (-0.1 if not s.get("is_q_mark") else 0.0)
        prev = f
    return S + qlike[None, :]


def monotonic_align(S: np.ndarray, threshold: float = MATCH_THRESHOLD) -> list[int | None]:
    """Pick at most one sentence per question, strictly increasing, maximizing Σ(score − threshold)."""
    n, m = S.shape
    dp = np.zeros((n + 1, m + 1))
    move = np.zeros((n + 1, m + 1), dtype=np.int8)  # 0 skip question, 1 skip sentence, 2 match
    for i in range(1, n + 1):
        for j in range(1, m + 1):
            best, mv = dp[i - 1][j], 0
            if dp[i][j - 1] > best:
                best, mv = dp[i][j - 1], 1
            gain = S[i - 1][j - 1] - threshold
            if gain >= 0 and dp[i - 1][j - 1] + gain > best:
                best, mv = dp[i - 1][j - 1] + gain, 2
            dp[i][j], move[i][j] = best, mv
    out: list[int | None] = [None] * n
    i, j = n, m
    while i > 0 and j > 0:
        mv = move[i][j]
        if mv == 2:
            out[i - 1] = j - 1
            i, j = i - 1, j - 1
        elif mv == 1:
            j -= 1
        else:
            i -= 1
    return out


def _blocks_from_matches(matches: list[int | None], S: np.ndarray, sentences: list[dict]) -> dict[int, tuple[int, int]]:
    """Extend each matched sentence forward over directly following question-like sentences."""
    taken = {j for j in matches if j is not None}
    blocks = {}
    for i, j in enumerate(matches):
        if j is None:
            continue
        end = j
        while end + 1 < len(sentences) and end + 1 not in taken:
            nxt = sentences[end + 1]
            if nxt["gap_before"] < 1.5 and (nxt.get("is_q_mark") or S[i][end + 1] >= MATCH_THRESHOLD * 0.8):
                end += 1
            else:
                break
        blocks[i] = (j, end)
    return blocks


def _additional(sentences: list[dict], occupied: set[int]) -> list[tuple[int, int]]:
    """Unmatched question-like sentences (asked by the interviewer but not in the list)."""
    out, prev, j = [], False, 0
    flags = []
    for s in sentences:
        f = is_question_sentence(s, prev)
        flags.append(f)
        prev = f
    while j < len(sentences):
        if flags[j] and j not in occupied and (sentences[j]["gap_before"] >= 0.8 or j == 0):
            k = j
            while k + 1 < len(sentences) and flags[k + 1] and k + 1 not in occupied:
                k += 1
            out.append((j, k))
            j = k + 1
        else:
            j += 1
    return out


def _segments(entered: list[dict], blocks: dict[int, tuple[int, int]], extra: list[tuple[int, int]],
              sentences: list[dict], S: np.ndarray | None) -> list[dict]:
    items = [("entered", i, a, b) for i, (a, b) in blocks.items()] + [("additional", None, a, b) for a, b in extra]
    items.sort(key=lambda x: x[2])
    segs = []
    for k, (src, qi, a, b) in enumerate(items):
        next_start = items[k + 1][2] if k + 1 < len(items) else len(sentences)
        spoken = " ".join(sentences[x]["text"] for x in range(a, b + 1))
        q_end = sentences[b]["e"]
        if b + 1 < next_start:
            a_start, a_end = sentences[b + 1]["s"], sentences[next_start - 1]["e"]
        else:  # no answer sentences before the next question
            a_start = q_end + 0.05
            a_end = sentences[next_start]["s"] - 0.05 if next_start < len(sentences) else q_end + 0.5
            a_end = max(a_end, a_start + 0.1)
        seg = {"index": len(segs), "source": src, "spoken_text": spoken,
               "q_start": sentences[a]["s"], "q_end": q_end, "a_start": a_start, "a_end": a_end}
        if src == "entered":
            q = entered[qi]
            seg.update({"question_id": q["id"], "question_text": q["text"], "question_title": q["text"],
                        "match_score": round(float(S[qi][a]), 3) if S is not None else None})
        else:
            seg.update({"question_id": None, "question_text": spoken, "question_title": spoken, "match_score": None})
        segs.append(seg)
    return segs


def align(entered: list[dict], words: list[dict], use_embeddings: bool = True,
          use_llm: bool = True) -> tuple[list[dict], list[str], str]:
    """Return (segments, ids of entered questions not detected, source)."""
    sentences = build_sentences(words)
    if not sentences or not entered:
        return [], [q["id"] for q in entered], "heuristic"
    S = score_matrix([q["text"] for q in entered], sentences, use_embeddings)
    matches = monotonic_align(S)
    blocks = _blocks_from_matches(matches, S, sentences)
    occupied = {x for a, b in blocks.values() for x in range(a, b + 1)}
    extra = _additional(sentences, occupied)
    source = "heuristic"

    if use_llm and gemini.available():
        try:
            fixed = gemini.repair_alignment(entered, sentences, blocks, extra)
            if fixed is not None:
                blocks, extra = fixed
                source = "gemini"
        except gemini.LLMUnavailable as e:
            log.warning("gemini alignment check unavailable: %s", e)

    segs = _segments(entered, blocks, extra, sentences, S)
    found = {s["question_id"] for s in segs if s["question_id"]}
    missing = [q["id"] for q in entered if q["id"] not in found]
    log.info("aligned %d/%d entered questions, %d additional (%s)", len(found), len(entered), len(extra), source)
    return segs, missing, source

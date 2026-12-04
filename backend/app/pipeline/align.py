"""Locate the questions the company entered inside the recording.

1. Candidate *dialogue windows*: 1–3 consecutive transcript sentences (Whisper-segment aware), so a question
   spread over several sentences, rephrased, or without a "?" can still be matched as one unit.
2. Score every (entered question, window) pair with fuzzy text similarity and multilingual embeddings, plus a
   bonus when the window contains a question-like sentence and a small penalty per extra sentence.
3. Two assignments:
   * order-constrained (dynamic programming, questions keep the entered order), and
   * unconstrained (best non-overlapping windows, any order).
   The unconstrained one is used only when it is clearly better; questions that then appear in a different
   order are flagged ``out_of_order`` (and need review). Questions still missing after the ordered pass are
   searched in the free parts of the recording the same way.
4. Every match gets a **confidence** from its score and its **margin** over the best alternative (another place
   for the same question, or another question for the same place). Low confidence, a small margin, an
   out-of-order match or a match Gemini disagreed with → status ``needs_review`` instead of ``confirmed``.
5. Speaker roles: when words carry a speaker label (``spk``, e.g. from diarization) windows must come from the
   interviewer (the speaker with the most question-like sentences). Without speaker labels the confidence is
   lowered a little and the report says roles were not verified.
6. Answers run from the end of a question block to the start of the next block. If there is no speech between
   them the answer is recorded as *not detected* (``answer_detected = False``) — no placeholder answer.
7. With a Gemini key, Gemini confirms/repairs the alignment (validated; any problem keeps the local result).
"""
from __future__ import annotations

import difflib
import logging

import numpy as np

from ..llm import gemini
from . import embeddings
from .segment import _starts_with_question_word, is_question_sentence
from .text_utils import build_sentences, tokens

log = logging.getLogger(__name__)

MATCH_THRESHOLD = 0.45      # floor: below this a window is never a match
MAX_WINDOW = 3              # sentences per dialogue window
MAX_INNER_GAP_S = 2.0       # a window does not span a longer silence (that is usually a turn change)
LENGTH_PENALTY = 0.03       # per extra sentence, so the tightest window wins ties
OUT_OF_ORDER_GAIN = 0.15    # unconstrained assignment must beat the ordered one by this much (total gain)
CONFIRM_CONFIDENCE = 0.55
CONFIRM_MARGIN = 0.08
NO_SPEAKER_FACTOR = 0.9     # confidence multiplier when speaker roles are unknown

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


# ---------------------------------------------------------------- windows & scores

def _speakers(sentences: list[dict], words: list[dict]) -> tuple[bool, object]:
    """Attach a speaker to each sentence when words carry ``spk``; return (known, interviewer speaker)."""
    if not words or not any("spk" in w for w in words):
        return False, None
    for s in sentences:
        labels = [words[k].get("spk") for k in range(s["w0"], s["w1"] + 1) if words[k].get("spk") is not None]
        s["spk"] = max(set(labels), key=labels.count) if labels else None
    votes: dict = {}
    prev = False
    for s in sentences:
        f = is_question_sentence(s, prev)
        prev = f
        if f and s.get("spk") is not None:
            votes[s["spk"]] = votes.get(s["spk"], 0) + 1
    if not votes:
        return False, None
    return True, max(votes, key=votes.get)


def candidate_windows(sentences: list[dict], speaker_known: bool = False, interviewer=None) -> list[tuple[int, int]]:
    """Windows of 1–3 sentences. A question usually ends the interviewer's turn, so a window that has a
    question-like sentence must end with one (otherwise it would swallow the start of the answer)."""
    out = []
    m = len(sentences)
    flags = _qlike_flags(sentences)
    qstart = [f or _starts_with_question_word(s["text"]) for f, s in zip(flags, sentences)]
    for a in range(m):
        if speaker_known and sentences[a].get("spk") != interviewer:
            continue
        for b in range(a, min(m, a + MAX_WINDOW)):
            if b > a and (sentences[b]["gap_before"] >= MAX_INNER_GAP_S
                          or (speaker_known and sentences[b].get("spk") != interviewer)):
                break
            if b > a:
                qs = qstart[a:b + 1]
                if (any(qs[1:]) and not qs[0]) or (qs[0] and not qs[-1]):
                    continue  # answer tail + question, or question + start of the answer
            out.append((a, b))
    return out


def _qlike_flags(sentences: list[dict]) -> list[bool]:
    flags, prev = [], False
    for s in sentences:
        f = is_question_sentence(s, prev)
        flags.append(f)
        prev = f
    return flags


def score_windows(questions: list[str], sentences: list[dict], windows: list[tuple[int, int]],
                  use_embeddings: bool = True) -> np.ndarray:
    """W[question, window] = text/embedding similarity of the merged window + question-likeness − length."""
    n, k = len(questions), len(windows)
    if not n or not k:
        return np.zeros((n, k))
    texts = [" ".join(sentences[x]["text"] for x in range(a, b + 1)) for a, b in windows]
    fuzzy = np.array([[text_similarity(q, t) for t in texts] for q in questions]).reshape(n, k)
    S = fuzzy
    if use_embeddings:
        vecs = embeddings.embed(questions + texts)
        if vecs is not None:
            emb = vecs[:n] @ vecs[n:].T
            S = np.maximum(fuzzy, 0.5 * fuzzy + 0.5 * emb)
    flags = _qlike_flags(sentences)
    bonus = np.zeros(k)
    for j, (a, b) in enumerate(windows):
        if any(flags[a:b + 1]):
            bonus[j] = 0.12
        elif not any(sentences[x].get("is_q_mark") for x in range(a, b + 1)):
            bonus[j] = -0.1
        bonus[j] -= LENGTH_PENALTY * (b - a)
    return S + bonus[None, :]


def score_matrix(questions: list[str], sentences: list[dict], use_embeddings: bool = True) -> np.ndarray:
    """Single-sentence scores (kept for diagnostics and tests)."""
    return score_windows(questions, sentences, [(j, j) for j in range(len(sentences))], use_embeddings)


# ---------------------------------------------------------------- assignments

def monotonic_align(S: np.ndarray, threshold: float = MATCH_THRESHOLD) -> list[int | None]:
    """Single-sentence order-constrained alignment (one column per sentence)."""
    n, m = S.shape
    windows = [(j, j) for j in range(m)]
    res = ordered_windows(S, windows, m, threshold)
    return [None if r is None else windows[r][0] for r in res]


def ordered_windows(W: np.ndarray, windows: list[tuple[int, int]], m: int,
                    threshold: float = MATCH_THRESHOLD) -> list[int | None]:
    """Order-constrained assignment: questions keep their order, windows don't overlap, max Σ(score − threshold)."""
    n = W.shape[0]
    by_start: dict[int, list[int]] = {}
    for j, (a, _) in enumerate(windows):
        by_start.setdefault(a, []).append(j)
    NEG = -1e9
    dp = np.full((n + 1, m + 1), NEG)
    dp[0, :] = 0.0
    back: dict[tuple[int, int], tuple] = {}
    for i in range(n + 1):
        for p in range(m + 1):
            cur = dp[i, p]
            if cur == NEG:
                continue
            if p < m and cur > dp[i, p + 1]:                      # skip a sentence
                dp[i, p + 1], back[(i, p + 1)] = cur, ("s", i, p)
            if i < n:
                if cur > dp[i + 1, p]:                            # question not detected
                    dp[i + 1, p], back[(i + 1, p)] = cur, ("q", i, p)
                for j in by_start.get(p, []):
                    g = W[i, j] - threshold
                    if g < 0:
                        continue
                    e = windows[j][1] + 1
                    if cur + g > dp[i + 1, e]:
                        dp[i + 1, e], back[(i + 1, e)] = cur + g, ("m", i, p, j)
    out: list[int | None] = [None] * n
    state = (n, int(np.argmax(dp[n])))
    while state in back:
        step = back[state]
        if step[0] == "m":
            out[step[1]] = step[3]
        state = (step[1], step[2])
    return out


def _overlap(w1: tuple[int, int], w2: tuple[int, int]) -> bool:
    return not (w1[1] < w2[0] or w2[1] < w1[0])


def free_windows(W: np.ndarray, windows: list[tuple[int, int]], threshold: float = MATCH_THRESHOLD,
                 taken: list[tuple[int, int]] | None = None, only: set[int] | None = None) -> dict[int, int]:
    """Greedy best non-overlapping windows in any order (optionally avoiding ``taken`` spans)."""
    cand = [(W[i, j], i, j) for i in range(W.shape[0]) if only is None or i in only
            for j in range(W.shape[1]) if W[i, j] >= threshold]
    cand.sort(reverse=True)
    used = list(taken or [])
    out: dict[int, int] = {}
    for s, i, j in cand:
        if i in out or any(_overlap(windows[j], u) for u in used):
            continue
        out[i] = j
        used.append(windows[j])
    return out


def _gain(W, res: dict[int, int], threshold=MATCH_THRESHOLD) -> float:
    return float(sum(W[i, j] - threshold for i, j in res.items()))


def _confidence(W, windows, i: int, j: int, speaker_known: bool) -> tuple[float, float, float]:
    """(confidence, score, margin). Margin = gap to the best alternative place or the best competing question."""
    s = float(W[i, j])
    alt_place = max([W[i, k] for k in range(W.shape[1]) if not _overlap(windows[k], windows[j])], default=0.0)
    # another entered question fitting the same spoken words (windows inside this one) is a true ambiguity;
    # a longer window that merely includes a neighbouring question is not
    wa, wb = windows[j]
    alt_q = max([W[o, k] for o in range(W.shape[0]) if o != i for k in range(W.shape[1])
                 if wa <= windows[k][0] and windows[k][1] <= wb], default=0.0)
    margin = s - max(float(alt_place), float(alt_q))
    conf = 0.6 * np.clip((s - MATCH_THRESHOLD) / 0.4, 0, 1) + 0.4 * np.clip(margin / 0.2, 0, 1)
    if not speaker_known:
        conf *= NO_SPEAKER_FACTOR
    return round(float(conf), 2), round(s, 3), round(margin, 3)


# ---------------------------------------------------------------- segments

def _additional(sentences: list[dict], occupied: set[int]) -> list[tuple[int, int]]:
    """Unmatched question-like sentences (asked by the interviewer but not in the list)."""
    flags = _qlike_flags(sentences)
    out, j = [], 0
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


def _extend_question_tails(blocks: dict[int, tuple[int, int]], sentences: list[dict]) -> dict[int, tuple[int, int]]:
    """A short sentence ending in "?" right after a matched question ("…and what did you do?") belongs to it."""
    starts = {a for a, _ in blocks.values()}
    out = {}
    for i, (a, b) in blocks.items():
        while (b + 1 < len(sentences) and b + 1 not in starts and sentences[b + 1].get("is_q_mark")
               and sentences[b + 1]["gap_before"] < 1.5 and len(sentences[b + 1]["text"].split()) <= 8):
            b += 1
        out[i] = (a, b)
    return out


def _segments(entered: list[dict], blocks: dict[int, tuple[int, int]], extra: list[tuple[int, int]],
              sentences: list[dict], matches: dict[int, dict]) -> list[dict]:
    items = [("entered", i, a, b) for i, (a, b) in blocks.items()] + [("additional", None, a, b) for a, b in extra]
    items.sort(key=lambda x: x[2])
    segs = []
    for k, (src, qi, a, b) in enumerate(items):
        next_start = items[k + 1][2] if k + 1 < len(items) else len(sentences)
        spoken = " ".join(sentences[x]["text"] for x in range(a, b + 1))
        q_end = sentences[b]["e"]
        if b + 1 < next_start:
            a_start, a_end, answered = sentences[b + 1]["s"], sentences[next_start - 1]["e"], True
        else:  # no speech between this question and the next one: say so, never invent an answer window
            a_start = a_end = q_end
            answered = False
        seg = {"index": len(segs), "source": src, "spoken_text": spoken, "answer_detected": answered,
               "q_start": sentences[a]["s"], "q_end": q_end, "a_start": a_start, "a_end": a_end}
        if src == "entered":
            q = entered[qi]
            seg.update({"question_id": q["id"], "question_text": q["text"], "question_title": q["text"],
                        "match_score": matches[qi]["score"], "match": matches[qi]})
        else:
            seg.update({"question_id": None, "question_text": spoken, "question_title": spoken, "match_score": None,
                        "match": {"status": "additional", "source": "question_like"}})
        segs.append(seg)
    return segs


def align(entered: list[dict], words: list[dict], use_embeddings: bool = True,
          use_llm: bool = True) -> tuple[list[dict], list[str], str]:
    """Return (segments, ids of entered questions not detected, source)."""
    sentences = build_sentences(words)
    if not sentences or not entered:
        return [], [q["id"] for q in entered], "heuristic"
    speaker_known, interviewer = _speakers(sentences, words)
    windows = candidate_windows(sentences, speaker_known, interviewer)
    W = score_windows([q["text"] for q in entered], sentences, windows, use_embeddings)
    method = "embedding" if use_embeddings and embeddings.embed(["x"]) is not None else "fuzzy"

    ordered = {i: j for i, j in enumerate(ordered_windows(W, windows, len(sentences))) if j is not None}
    free = free_windows(W, windows)
    out_of_order: set[int] = set()
    if _gain(W, free) > _gain(W, ordered) + OUT_OF_ORDER_GAIN:
        chosen = free
    else:
        chosen = dict(ordered)
        missing = set(range(len(entered))) - set(chosen)
        extra_found = free_windows(W, windows, MATCH_THRESHOLD + 0.1, [windows[j] for j in chosen.values()], missing)
        chosen.update(extra_found)
    by_order = sorted(chosen, key=lambda i: windows[chosen[i]][0])
    for pos, i in enumerate(by_order):  # entered order broken → flag the questions that jump back
        if any(o > i for o in by_order[:pos]):
            out_of_order.add(i)

    matches: dict[int, dict] = {}
    blocks: dict[int, tuple[int, int]] = {}
    for i, j in chosen.items():
        conf, s, margin = _confidence(W, windows, i, j, speaker_known)
        blocks[i] = windows[j]
        matches[i] = {"score": s, "margin": margin, "confidence": conf, "source": method,
                      "out_of_order": i in out_of_order, "speaker_verified": speaker_known}
    blocks = _extend_question_tails(blocks, sentences)
    occupied = {x for a, b in blocks.values() for x in range(a, b + 1)}
    extra = _additional(sentences, occupied)
    source = "heuristic"

    if use_llm and gemini.available():
        try:
            fixed = gemini.repair_alignment(entered, sentences, blocks, extra)
            if fixed is not None:
                g_blocks, extra = fixed
                source = "gemini"
                matches = _merge_gemini(entered, sentences, W, windows, blocks, g_blocks, matches, speaker_known,
                                        use_embeddings)
                blocks = g_blocks
        except gemini.LLMUnavailable as e:
            log.warning("gemini alignment check unavailable: %s", e)

    for i, mt in matches.items():
        ok = mt["confidence"] >= CONFIRM_CONFIDENCE and mt["margin"] >= CONFIRM_MARGIN and not mt["out_of_order"]
        mt["status"] = "confirmed" if ok and not mt.get("disputed") else "needs_review"
    segs = _segments(entered, blocks, extra, sentences, matches)
    found = {s["question_id"] for s in segs if s["question_id"]}
    missing_ids = [q["id"] for q in entered if q["id"] not in found]
    log.info("aligned %d/%d entered questions (%d need review), %d additional (%s)", len(found), len(entered),
             sum(m["status"] == "needs_review" for m in matches.values()), len(extra), source)
    return segs, missing_ids, source


def _merge_gemini(entered, sentences, W, windows, local_blocks, g_blocks, local_matches, speaker_known,
                  use_embeddings) -> dict[int, dict]:
    """Confidence after Gemini: agreement raises it; a place only Gemini proposed is scored locally and marked."""
    out: dict[int, dict] = {}
    for i, (a, b) in g_blocks.items():
        loc = local_blocks.get(i)
        if loc and _overlap(loc, (a, b)):
            mt = dict(local_matches[i])
            mt["confidence"] = round(min(1.0, mt["confidence"] + 0.2), 2)
            mt["source"] = f"{mt['source']}+gemini"
            out[i] = mt
            continue
        j = windows.index((a, b)) if (a, b) in windows else None
        if j is not None:
            conf, s, margin = _confidence(W, windows, i, j, speaker_known)
        else:  # Gemini used a longer span than the local windows: score it directly
            text = " ".join(sentences[x]["text"] for x in range(a, b + 1))
            s = round(float(score_windows([entered[i]["text"]], sentences, [(a, b)], use_embeddings)[0, 0]), 3)
            conf, margin = round(0.6 * float(np.clip((s - MATCH_THRESHOLD) / 0.4, 0, 1)), 2), 0.0
            log.debug("gemini span %s for %s: %s", (a, b), entered[i]["id"], text[:60])
        out[i] = {"score": s, "margin": margin, "confidence": conf, "source": "gemini",
                  "out_of_order": local_matches.get(i, {}).get("out_of_order", False),
                  "speaker_verified": speaker_known, "disputed": loc is not None}
    for i, mt in local_matches.items():
        if i not in out and mt["confidence"] >= 0.8:  # Gemini dropped a strong local match: keep it, ask for review
            if all(not _overlap(local_blocks[i], g) for g in g_blocks.values()):
                g_blocks[i] = local_blocks[i]
                out[i] = {**mt, "disputed": True}
    return out

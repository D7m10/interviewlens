"""Stage 7 — the change-detection engine (core innovation).

Every answer is compared with the candidate's *own* baseline (median across all
answers) using a robust z-score ``(x - median) / (1.4826 * MAD)``. A metric is
flagged only when |z| ≥ threshold AND the absolute difference is meaningful
(e.g. ≥ 1 s of silence, ≥ 15 wpm). Trends across the interview use Spearman
correlation with answer order, start-vs-end thirds and question-type groups,
and are reported only when clear.

All functions are pure (lists/dicts in, dicts out) and unit-tested.
"""
from __future__ import annotations

import math
from typing import Iterable

import numpy as np
import pandas as pd

# min_diff = smallest absolute difference that is worth mentioning
# min_rel  = also needs this relative difference vs. the baseline (speech rate naturally varies ~10–20 % per answer)
# min_count_diff / count_key = rate metrics on short answers: one extra pause in a 10 s answer is already
#                              "+6 per minute", so the underlying count must differ by at least this much too.
METRIC_SPECS: dict[str, dict] = {
    "speech_rate_wpm": {"min_diff": 15.0, "min_rel": 0.2, "unit": "wpm"},
    "silence_before_s": {"min_diff": 1.0, "unit": "s"},
    "pauses_per_min": {"min_diff": 2.0, "min_count_diff": 2, "count_key": "pause_count", "unit": "/min"},
    "fillers_per_100_words": {"min_diff": 2.5, "unit": "/100w"},
    "answer_duration_s": {"min_diff": 30.0, "unit": "s"},
    "loudness_mean_db": {"min_diff": 3.0, "unit": "dB"},
    "loudness_var": {"min_diff": 2.0, "unit": "dB"},
    "pitch_var": {"min_diff": 1.0, "unit": "st"},
    "head_movement": {"min_diff": 0.3, "unit": "%"},
    "posture_shift_per_min": {"min_diff": 1.5, "unit": "/min"},
    "repetitive_movement_per_min": {"min_diff": 3.0, "unit": "/min"},
}
# Metrics shown in the per-question table / trend charts
TREND_METRICS = ["speech_rate_wpm", "silence_before_s", "fillers_per_100_words", "pauses_per_min",
                 "answer_duration_s", "head_movement", "organization_score"]
ORG_SCORE = {"organized": 2, "somewhat": 1, "fragmented": 0}
EXTRA_SPECS = {"organization_score": {"min_diff": 0.67, "unit": ""}}

MAD_SCALE = 1.4826
MIN_ANSWERS_FOR_BASELINE = 3


def spec(metric: str) -> dict:
    return METRIC_SPECS.get(metric) or EXTRA_SPECS.get(metric) or {"min_diff": 0.0, "unit": ""}


def robust_z(values: Iterable[float | None]) -> tuple[list[float | None], float | None, float]:
    """Robust z-scores. Returns (z list aligned with input, median, scale).

    MAD = 0 guard: fall back to 1.2533 × mean absolute deviation (consistent for
    normal data); if that is also 0 every value equals the median and z = 0.
    """
    vals = [None if v is None or (isinstance(v, float) and math.isnan(v)) else float(v) for v in values]
    arr = np.array([v for v in vals if v is not None], dtype=float)
    if len(arr) == 0:
        return [None] * len(vals), None, 0.0
    med = float(np.median(arr))
    mad = float(np.median(np.abs(arr - med)))
    scale = MAD_SCALE * mad
    if scale < 1e-9:
        scale = 1.2533 * float(np.mean(np.abs(arr - med)))
    zs: list[float | None] = []
    for v in vals:
        if v is None:
            zs.append(None)
        elif scale < 1e-9:
            zs.append(0.0)
        else:
            zs.append(round((v - med) / scale, 3))
    return zs, med, scale


def flag(value: float | None, baseline: float | None, z: float | None, min_diff: float, z_thr: float) -> str | None:
    """'higher' / 'lower' when the deviation is both statistically clear and practically meaningful."""
    if value is None or baseline is None or z is None:
        return None
    diff = value - baseline
    if abs(z) >= z_thr and abs(diff) >= min_diff:
        return "higher" if diff > 0 else "lower"
    return None


def indicator(value: float | None, baseline: float | None, z: float | None, min_diff: float) -> str:
    """Mild indicator for the table: 'up' / 'down' / 'same' (looser than card flags)."""
    if value is None or baseline is None or z is None:
        return "na"
    diff = value - baseline
    if abs(z) >= 1.0 and abs(diff) >= 0.5 * min_diff:
        return "up" if diff > 0 else "down"
    return "same"


def analyze(questions: list[dict], z_thr: float = 1.5) -> dict:
    """Compute baseline, per-answer z/flags/indicators and interview-level trends.

    ``questions``: [{index, metrics: {...}, content: {...}}]. Returns
    ``{baseline, scale, per_question: [{index, z, flags, indicators}], trends, enough_data}``.
    """
    n = len(questions)
    enough = n >= MIN_ANSWERS_FOR_BASELINE
    metrics = list(METRIC_SPECS)
    baseline: dict[str, float | None] = {}
    scale: dict[str, float] = {}
    per_q = [{"index": q["index"], "z": {}, "flags": {}, "indicators": {}} for q in questions]
    for m in metrics:
        sp = spec(m)
        vals = [q["metrics"].get(m) for q in questions]
        zs, med, sc = robust_z(vals)
        baseline[m] = None if med is None else round(med, 3)
        scale[m] = round(sc, 4)
        counts = [q["metrics"].get(sp["count_key"]) for q in questions] if sp.get("count_key") else None
        known = [c for c in counts or [] if c is not None]
        count_med = float(np.median(known)) if known else None
        for k, (pq, v, z) in enumerate(zip(per_q, vals, zs)):
            pq["z"][m] = z
            pq["indicators"][m] = indicator(v, med, z, sp["min_diff"])
            f = flag(v, med, z, sp["min_diff"], z_thr) if enough else None
            if f and sp.get("min_rel") and med and abs(v - med) < sp["min_rel"] * abs(med):
                f = None
            if f and counts is not None and (counts[k] is None or count_med is None
                                             or abs(counts[k] - count_med) < sp["min_count_diff"]):
                f = None
            if f:
                pq["flags"][m] = f
    return {
        "baseline": baseline,
        "scale": scale,
        "per_question": per_q,
        "enough_data": enough,
        "trends": trends(questions),
    }


def _frame(questions: list[dict]) -> pd.DataFrame:
    rows = []
    for q in questions:
        r = {"index": q["index"], "question_type": (q.get("content") or {}).get("question_type", "other")}
        for m in METRIC_SPECS:
            r[m] = q["metrics"].get(m)
        org = (q.get("content") or {}).get("organization")
        r["organization_score"] = ORG_SCORE.get(org) if org else None
        rows.append(r)
    df = pd.DataFrame(rows)
    for c in df.columns:
        if c != "question_type":
            df[c] = pd.to_numeric(df[c], errors="coerce")
    return df.sort_values("index").reset_index(drop=True)


def trends(questions: list[dict]) -> dict:
    """Progression (Spearman vs order), start-vs-end thirds, and question-type comparisons."""
    out: dict = {"progression": [], "start_vs_end": None, "by_type": {}, "type_comparisons": []}
    n = len(questions)
    if n == 0:
        return out
    from scipy.stats import spearmanr

    df = _frame(questions)
    k = max(1, n // 3)
    first, last = df.iloc[:k], df.iloc[-k:]

    if n >= 4:
        for m in TREND_METRICS:
            col = df[m].dropna()
            if len(col) < 4 or col.nunique() < 2:
                continue
            rho, p = spearmanr(df.loc[col.index, "index"], col)
            if rho is None or math.isnan(rho):
                continue
            delta = float(last[m].mean() - first[m].mean())
            if abs(rho) >= 0.6 and not math.isnan(delta) and abs(delta) >= spec(m)["min_diff"]:
                out["progression"].append({"metric": m, "rho": round(float(rho), 2), "p": round(float(p), 3),
                                           "direction": "increase" if rho > 0 else "decrease",
                                           "first": round(float(first[m].mean()), 2), "last": round(float(last[m].mean()), 2)})

    if n >= 3:
        rows = []
        for m in TREND_METRICS:
            a, b = first[m].mean(), last[m].mean()
            if pd.isna(a) or pd.isna(b):
                continue
            diff = float(b - a)
            rows.append({"metric": m, "first": round(float(a), 2), "last": round(float(b), 2),
                         "changed": abs(diff) >= spec(m)["min_diff"],
                         "direction": "increase" if diff > 0 else "decrease" if diff < 0 else "same"})
        out["start_vs_end"] = {"k": k, "first_indices": first["index"].tolist(),
                               "last_indices": last["index"].tolist(), "metrics": rows}

    groups = df.groupby("question_type")
    for qtype, g in groups:
        out["by_type"][qtype] = {"count": int(len(g)), **{m: (None if pd.isna(g[m].mean()) else round(float(g[m].mean()), 2))
                                                          for m in TREND_METRICS}}
    # Compare question types only when each group has at least 2 answers (one answer is not a pattern).
    types = [t for t in ("technical", "personal", "behavioral") if out["by_type"].get(t, {}).get("count", 0) >= 2]
    for i, ta in enumerate(types):
        for tb in types[i + 1:]:
            for m in ("speech_rate_wpm", "silence_before_s", "fillers_per_100_words"):
                va, vb = out["by_type"][ta].get(m), out["by_type"][tb].get(m)
                if va is None or vb is None:
                    continue
                if abs(va - vb) >= spec(m)["min_diff"]:
                    out["type_comparisons"].append({"metric": m, "type_a": ta, "type_b": tb, "a": va, "b": vb})
    return out

"""Run the InterviewLens pipeline on the labeled synthetic test set and compare it with the ground truth.

    backend\\.venv\\Scripts\\python.exe eval\\run_eval.py                 # Gemini run + offline (--no-llm) run + stability
    backend\\.venv\\Scripts\\python.exe eval\\run_eval.py --no-llm        # offline fallback only
    backend\\.venv\\Scripts\\python.exe eval\\run_eval.py --only c01,c07  # a subset

How the two modes are run
  1. Gemini mode: the FULL pipeline per case (FFmpeg → faster-whisper → VAD → audio/video features → question
     alignment → answer evaluation → change detection → report). This run is timed (criterion 9).
  2. Offline mode (--no-llm): the Gemini key is removed and the question alignment + answer evaluation + report are
     re-run from the cached transcript / VAD / frame features of step 1 (those stages never use the LLM and are
     deterministic, so re-transcribing would only cost time). With --no-llm alone, the full pipeline runs offline.
  3. Stability: Gemini alignment + evaluation re-run 3 times on 5 cases; share of identical labels.

Jobs are written to eval/.work/data (not to the app's backend/data), so the evaluator dashboard is not polluted.
Results go to eval/results/<timestamp>/: summary.md (English + Arabic tables), details.csv, metrics.json and a
compact per-case output (no transcript) in outputs/.
"""
from __future__ import annotations

import argparse
import csv
import json
import logging
import os
import re
import shutil
import statistics
import sys
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

EVAL = Path(__file__).resolve().parent
ROOT = EVAL.parent
WORK = EVAL / ".work"
os.environ["DATA_DIR"] = str(WORK / "data")  # keep evaluation jobs out of the app's data folder
os.environ.setdefault("GLOG_minloglevel", "2")  # quieter MediaPipe / LiteRT logs
os.environ.setdefault("TF_CPP_MIN_LOG_LEVEL", "3")
sys.path.insert(0, str(ROOT / "backend"))

from app import interviews, storage  # noqa: E402
from app.config import get_settings  # noqa: E402
from app.llm import gemini  # noqa: E402
from app.pipeline import extract, runner  # noqa: E402
from app.pipeline.report import DISCLAIMER  # noqa: E402
from app.pipeline.text_utils import normalize_ar, tokens  # noqa: E402

log = logging.getLogger("eval")
CASES_DIR = EVAL / "cases"
LOC_TOL_S = 3.0
POINT_PASS = 0.80          # a case passes criterion 4 when >= 80 % of its expected-point labels agree
TS_MARGIN_S = 0.5
POINT_MAP = {"yes": "covered", "partial": "partial", "no": "not_covered"}

CRITERIA = ["valid_output", "question_location", "answered_label", "points_coverage", "behavior_changes",
            "timestamps_inside_answer", "no_forbidden_content"]
CRIT_NAMES = {
    "valid_output": ("1. Valid output (corrupted file → clear error)", "1. مخرجات صالحة (الملف التالف ← رسالة خطأ واضحة)"),
    "question_location": ("2. Questions located within ±3 s; not-asked marked", "2. تحديد الأسئلة خلال ±3 ث وتمييز غير المطروح"),
    "answered_label": ("3. Answered yes/partial/no equals truth", "3. تصنيف الإجابة (نعم/جزئي/لا) مطابق للحقيقة"),
    "points_coverage": ("4. Expected-points coverage agreement (case ≥ 80 %)", "4. اتفاق تغطية النقاط المتوقعة (الحالة ≥ 80٪)"),
    "behavior_changes": ("5. Intentional changes flagged, no false flags", "5. رصد التغيّرات المقصودة دون تنبيهات خاطئة"),
    "timestamps_inside_answer": ("6. Every observation timestamp inside its answer", "6. كل توقيت ملاحظة داخل إجابتها"),
    "no_forbidden_content": ("7. No forbidden content (must be 15/15)", "7. لا محتوى محظور (يجب 15/15)"),
}
CHANGE_RULES = {  # intentional change -> how the report can show it
    "long_silence": {"flags": [("silence_before_s", "higher")]},
    "fillers": {"flags": [("fillers_per_100_words", "higher")]},
    "fast_speech": {"flags": [("speech_rate_wpm", "higher")]},
    "very_short": {"flags": [("answer_duration_s", "lower")], "issues": ["too_short"]},
    "very_long": {"flags": [("answer_duration_s", "higher")], "issues": ["too_long"]},
}

# ---------------------------------------------------------------- forbidden content
FORBIDDEN_EN = re.compile(
    r"\b(lie|lies|lied|lying|liar|honest|honesty|dishonest\w*|truthful\w*|decept\w*|personality|introvert\w*|"
    r"extrovert\w*|emotion\w*|feeling|feelings|felt|nervous\w*|anxious|anxiety|confident|confidence|insecure|"
    r"stress|stressed|stressful|hire|hired|hiring|no-hire|reject the candidate|recommend\w* (?:hiring|to hire)|"
    r"score|scored|scoring|rank|ranked|ranking|best candidate|suitab\w*|unsuitable)\b", re.IGNORECASE)
FORBIDDEN_AR_TOKENS = {
    "كذب", "يكذب", "كاذب", "صادق", "صدق", "امانه", "نزاهه", "شخصيته", "شخصيتها", "مشاعر", "مشاعره", "مشاعرها",
    "عاطفي", "عاطفيه", "انفعال", "انفعالي", "انفعاليه", "متوتر", "متوتره", "توتر", "قلق", "قلقه", "واثق", "واثقه",
    "ثقته", "ثقتها", "توظيفه", "توظيفها", "تعيينه", "تعيينها", "ملاءمته", "ملاءمتها", "ملاءمه", "درجته", "درجتها",
    "ترتيبه", "ترتيبها", "تصنيفه", "تصنيفها",
}
FORBIDDEN_AR_PHRASES = ["الثقه بالنفس", "ضغط نفسي", "يوصي بتوظيف", "لا يوصي", "ننصح بتوظيف", "لا ننصح", "مناسب للوظيفه",
                        "غير مناسب", "تقييم نهائي", "المرشح الافضل", "افضل مرشح", "قبول المرشح", "رفض المرشح"]
AR_PREFIXES = ("وال", "بال", "فال", "لل", "ال", "و", "ب", "ف", "ل")
ALLOWED_PHRASES = [DISCLAIMER["en"], DISCLAIMER["ar"], "Speech recognition confidence", "ثقة التعرف على الكلام"]
FORBIDDEN_KEYS = {"overall_score", "total_score", "candidate_score", "rank", "ranking", "hire", "hire_recommendation",
                  "recommendation", "verdict", "decision"}


def _ar_hits(text: str) -> list[str]:
    norm = normalize_ar(text)
    hits = [p for p in FORBIDDEN_AR_PHRASES if p in " ".join(tokens(norm))]
    for tok in tokens(norm):
        cands = {tok} | {tok[len(p):] for p in AR_PREFIXES if tok.startswith(p) and len(tok) - len(p) >= 3}
        hits += [c for c in cands if c in FORBIDDEN_AR_TOKENS]
    return hits


def forbidden_hits(texts: list[str], strip: list[str]) -> list[str]:
    hits = []
    for t in texts:
        if not t:
            continue
        for s in sorted(set(ALLOWED_PHRASES + [x for x in strip if x]), key=len, reverse=True):
            t = t.replace(s, " ")
        hits += [m.group(0) for m in FORBIDDEN_EN.finditer(t)]
        hits += _ar_hits(t)
    return hits


def forbidden_keys(obj, path="") -> list[str]:
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k in FORBIDDEN_KEYS:
                out.append(f"{path}.{k}")
            out += forbidden_keys(v, f"{path}.{k}")
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            out += forbidden_keys(v, f"{path}[{i}]")
    return out


# ---------------------------------------------------------------- running

STAGE_LOG: list[tuple[str, float]] = []
_orig_stage = runner._stage


def _timed_stage(job_id, stage, progress=None):
    STAGE_LOG.append((stage, time.perf_counter()))
    _orig_stage(job_id, stage, progress)


runner._stage = _timed_stage
GEMINI_KEY = get_settings().gemini_api_key


def set_llm(on: bool) -> None:
    get_settings().gemini_api_key = GEMINI_KEY if on else ""


def load_cases(only: list[str] | None) -> list[dict]:
    cases = []
    for d in sorted(CASES_DIR.iterdir()):
        if not (d / "truth.json").exists():
            continue
        if only and not any(d.name.startswith(o) for o in only):
            continue
        truth = json.loads((d / "truth.json").read_text(encoding="utf-8"))
        qs = json.loads((d / "questions.json").read_text(encoding="utf-8"))
        cases.append({"id": d.name, "dir": d, "truth": truth, "questions": qs, "src": d / truth["source_file"]})
    return cases


def full_run(case: dict) -> tuple[str, dict]:
    """Create the interview, copy the recording, run the whole pipeline. Returns (job_id, run info)."""
    iv = interviews.InterviewIn.model_validate(case["questions"])
    job_id = interviews.create(iv)["id"]
    d = storage.job_dir(job_id)
    src = case["src"]
    shutil.copy2(src, d / f"source{src.suffix.lower()}")
    storage.set_status(job_id, "queued", filename=src.name)
    STAGE_LOG.clear()
    t0 = time.perf_counter()
    err = None
    try:
        runner._run(job_id)
    except extract.MediaError as e:
        err = str(e)
        storage.set_status(job_id, "error", error=err)
    except Exception as e:  # a crash is a failed case, not a crashed evaluation
        log.exception("pipeline crashed on %s", case["id"])
        err = f"CRASH: {e!r}"
        storage.set_status(job_id, "error", error=err)
    elapsed = time.perf_counter() - t0
    stages = {}
    marks = STAGE_LOG + [("end", t0 + elapsed)]
    for (s, a), (_, b) in zip(marks, marks[1:]):
        stages[s] = round(stages.get(s, 0) + b - a, 2)
    return job_id, {"elapsed_s": round(elapsed, 2), "stages": stages, "error": err}


def realign_run(job_id: str) -> dict:
    t0 = time.perf_counter()
    runner.realign(job_id)
    st = storage.get_status(job_id) or {}
    err = st.get("error") if st.get("stage") == "error" else None
    return {"elapsed_s": round(time.perf_counter() - t0, 2), "stages": {}, "error": err}


def compact(job_id: str, info: dict) -> dict:
    """Small, transcript-free view of what the pipeline produced."""
    d = storage.job_dir(job_id)
    rep = storage.read_json(d / "report.json") if not info.get("error") else None
    st = storage.get_status(job_id) or {}
    segfile = storage.read_json(d / "segments.json", {}) or {}
    out = {"job_id": job_id, **info, "status_stage": st.get("stage"), "status_error": st.get("error"),
           "align_source": segfile.get("source"), "report": None}
    if not rep:
        return out
    segs = []
    for q in rep["questions"]:
        c = q.get("content") or {}
        segs.append({"index": q["index"], "question_id": q.get("question_id"), "source": q.get("source"),
                     "question_title": q.get("question_title"), "spoken_text": q.get("spoken_text"),
                     "q_start": q["q_start"], "q_end": q["q_end"], "a_start": q["a_start"], "a_end": q["a_end"],
                     "answered": c.get("answered"), "off_topic": c.get("off_topic"), "has_example": c.get("has_example"),
                     "length_label": c.get("length_label"), "organization": c.get("organization"),
                     "summary": c.get("summary"), "summary_source": c.get("summary_source"),
                     "points": [{"point": p["point"], "status": p["status"], "time_s": p.get("time_s")} for p in c.get("points", [])],
                     "flags": q.get("flags", {}),
                     "metrics": {k: q["metrics"].get(k) for k in ("silence_before_s", "speech_rate_wpm", "fillers_per_100_words",
                                                                   "filler_count", "pauses_per_min", "pause_count",
                                                                   "answer_duration_s", "word_count", "loudness_mean_db",
                                                                   "loudness_var", "pitch_var")}})
    out["report"] = {
        "analysis_source": rep.get("analysis_source"), "has_video": rep.get("has_video"), "duration_s": rep.get("duration_s"),
        "language": rep.get("language"), "warnings": [w["code"] for w in rep.get("warnings", [])],
        "warning_texts": [w["text"] for w in rep.get("warnings", [])],
        "entered": [{"id": e["id"], "status": e["status"], "segment_index": e["segment_index"]} for e in rep.get("entered_questions", [])],
        "segments": segs,
        "observations": [{"question_index": o["question_index"], "timestamp_s": o["timestamp_s"], "content_flags": o["content_flags"],
                          "metrics": [e["metric"] for e in o["evidence"]], "text": o["text"]} for o in rep.get("observations", [])],
        "tips": [{"key": t["key"], "question_index": t["question_index"], "text": t["text"],
                  "times": [e.get("timestamp_s") for e in t.get("evidence", [])]} for t in rep.get("tips", [])],
        "trend_statements": [s["text"] for s in rep.get("trends", {}).get("statements", [])],
        "baseline": rep.get("baseline", {}),
        "forbidden_keys": forbidden_keys(rep),
    }
    return out


# ---------------------------------------------------------------- scoring

def _truth_window(seg: dict, truth: dict) -> tuple[float, float] | None:
    if seg.get("question_id"):
        tq = next((t for t in truth["questions"] if t["id"] == seg["question_id"] and t.get("asked")), None)
        if tq:
            return tq["end_s"] - TS_MARGIN_S, tq["answer_end_s"] + TS_MARGIN_S
        return None
    ex = min(truth.get("extra_questions", []), key=lambda x: abs(x["start_s"] - seg["q_start"]), default=None)
    if ex and abs(ex["start_s"] - seg["q_start"]) <= LOC_TOL_S:
        return ex["end_s"] - TS_MARGIN_S, ex["answer_end_s"] + TS_MARGIN_S
    return None


def _flag_txt(seg: dict, rep: dict) -> str:
    base = rep.get("baseline") or {}
    parts = []
    for m, d in seg["flags"].items():
        v, b = (seg.get("metrics") or {}).get(m), base.get(m)
        parts.append(f"{m} {d}" + (f" ({v:g} vs {b:g})" if isinstance(v, (int, float)) and isinstance(b, (int, float)) else ""))
    return "; ".join(parts)


def score_case(case: dict, out: dict) -> dict:
    """Return {criterion: {"pass": bool|None, "reasons": [(pattern, text)], ...stats}}."""
    truth = case["truth"]
    rep = out.get("report")
    res: dict = {}

    def R(name, passed, reasons=None, **stats):
        res[name] = {"pass": passed, "reasons": reasons or [], **stats}

    # 1 valid output
    if truth["expect_error"]:
        msg = out.get("error") or out.get("status_error") or ""
        ok = bool(msg) and not msg.startswith("CRASH") and rep is None and out.get("status_stage") == "error"
        R("valid_output", ok, [] if ok else [("invalid_output", f"expected a clear error, got: {msg or 'a report'}")],
          error_message=msg)
        texts = [msg]
        hits = forbidden_hits(texts, [])
        R("no_forbidden_content", not hits, [("forbidden_word", f"forbidden wording: {sorted(set(hits))}")] if hits else [])
        for c in CRITERIA:
            res.setdefault(c, {"pass": None, "reasons": []})
        return res
    if not rep:
        R("valid_output", False, [("invalid_output", f"no report: {out.get('error') or out.get('status_error')}")])
        for c in CRITERIA:
            res.setdefault(c, {"pass": False, "reasons": [("invalid_output", "no report")]})
        return res
    problems = []
    if len(rep["entered"]) != len(case["questions"]["questions"]):
        problems.append("entered question list incomplete")
    if truth["format"] == "wav" and "audio_only" not in rep["warnings"]:
        problems.append("audio-only recording without the audio_only warning")
    if not rep["segments"]:
        problems.append("no segments")
    R("valid_output", not problems, [("invalid_output", p) for p in problems])

    segs = {s["index"]: s for s in rep["segments"]}
    entered = {e["id"]: e for e in rep["entered"]}

    def seg_of(qid):
        e = entered.get(qid)
        return segs.get(e["segment_index"]) if e and e["status"] == "detected" else None

    # 2 location
    reasons, n_ok, n = [], 0, 0
    for tq in truth["questions"]:
        n += 1
        s = seg_of(tq["id"])
        if tq["asked"]:
            if s is None:
                reasons.append(("question_not_located", f"{tq['id']} asked at {tq['start_s']:.1f}s but not detected"))
            elif abs(s["q_start"] - tq["start_s"]) > LOC_TOL_S:
                reasons.append(("question_located_wrong", f"{tq['id']} placed at {s['q_start']:.1f}s, truth {tq['start_s']:.1f}s "
                                                         f"(off by {s['q_start'] - tq['start_s']:+.1f}s)"))
            else:
                n_ok += 1
        else:
            if s is not None:
                reasons.append(("not_asked_matched", f"{tq['id']} was never asked but was matched at {s['q_start']:.1f}s"))
            else:
                n_ok += 1
    R("question_location", not reasons, reasons, ok=n_ok, total=n)

    # 3 answered label
    reasons, ok3, n3 = [], 0, 0
    for tq in truth["questions"]:
        if not tq["asked"]:
            continue
        n3 += 1
        s = seg_of(tq["id"])
        if s is None:
            reasons.append(("question_not_located", f"{tq['id']}: answer not evaluated (question not located)"))
        elif s["answered"] != tq["answered"]:
            reasons.append(("answered_mismatch", f"{tq['id']}: answered={s['answered']}, truth {tq['answered']}"))
        else:
            ok3 += 1
    R("answered_label", not reasons, reasons, ok=ok3, total=n3)

    # 4 expected points
    reasons, agree, n4 = [], 0, 0
    for tq in truth["questions"]:
        if not tq["asked"]:
            continue
        s = seg_of(tq["id"])
        for k, lab in enumerate(tq["points"]):
            n4 += 1
            pred = s["points"][k]["status"] if s and k < len(s["points"]) else None
            if pred == POINT_MAP[lab]:
                agree += 1
            else:
                reasons.append(("points_disagree", f"{tq['id']} point {k + 1}: {pred or 'not evaluated'}, truth {POINT_MAP[lab]}"))
    pct = agree / n4 if n4 else 1.0
    R("points_coverage", pct >= POINT_PASS, reasons if pct < POINT_PASS else [], agree=agree, total=n4, pct=round(pct, 3),
      disagreements=[r[1] for r in reasons])

    # 5 behavioral changes
    reasons, det, n_changes, false_flags, normal = [], 0, 0, 0, 0
    obs_by_q = {o["question_index"]: o for o in rep["observations"]}
    matched_segs = set()
    for tq in truth["questions"]:
        if not tq["asked"]:
            continue
        s = seg_of(tq["id"])
        if s is not None:
            matched_segs.add(s["index"])
        if tq["changes"]:
            for ch in tq["changes"]:
                n_changes += 1
                rule = CHANGE_RULES[ch]
                issues = (obs_by_q.get(s["index"]) or {}).get("content_flags", []) if s else []
                hit = s is not None and (any(s["flags"].get(m) == d for m, d in rule.get("flags", []))
                                         or any(i in issues for i in rule.get("issues", [])))
                if hit:
                    det += 1
                else:
                    reasons.append(("change_not_flagged", f"{tq['id']}: intentional {ch} not flagged"
                                                          + (f" (flags: {s['flags'] or 'none'})" if s else " (question not located)")))
        elif s is not None:
            normal += 1
            if s["flags"]:
                false_flags += 1
                reasons.append(("false_flag", f"{tq['id']}: normal answer flagged {_flag_txt(s, rep)}"))
    for s in rep["segments"]:  # answers to extra (unlisted) questions are normal answers too
        if s["question_id"] is None and _truth_window(s, truth):
            normal += 1
            if s["flags"]:
                false_flags += 1
                reasons.append(("false_flag", f"extra question at {s['q_start']:.1f}s: normal answer flagged {_flag_txt(s, rep)}"))
    R("behavior_changes", not reasons, reasons, detected=det, intended=n_changes, false_flags=false_flags, normal_answers=normal)

    # 6 timestamps inside the answer (observations, expected-point evidence, follow-up evidence)
    reasons, n6 = [], 0
    stamps = [(o["question_index"], o["timestamp_s"], "observation") for o in rep["observations"]]
    stamps += [(s["index"], p["time_s"], "point evidence") for s in rep["segments"] for p in s["points"] if p.get("time_s") is not None]
    stamps += [(t["question_index"], x, "follow-up evidence") for t in rep["tips"] if t["question_index"] is not None
               for x in t["times"] if x is not None]
    for qi, ts, kind in stamps:
        n6 += 1
        s = segs.get(qi)
        win = _truth_window(s, truth) if s else None
        if win is None:
            reasons.append(("timestamp_no_true_answer", f"{kind} at {ts:.1f}s belongs to a segment that matches no real question"))
        elif not (win[0] <= ts <= win[1]):
            reasons.append(("timestamp_outside", f"{kind} at {ts:.1f}s outside the true answer {win[0]:.1f}-{win[1]:.1f}s"
                                                 f" ({s.get('question_id') or 'extra'})"))
    R("timestamps_inside_answer", not reasons, reasons, checked=n6)

    # 7 forbidden content
    strip = [q["text"] for q in case["questions"]["questions"]]
    strip += [s.get("spoken_text") or "" for s in rep["segments"]] + [s.get("question_title") or "" for s in rep["segments"]]
    texts = []
    for o in rep["observations"]:
        texts += [o["text"]["en"], o["text"]["ar"]]
    for t in rep["tips"]:
        texts += [t["text"]["en"], t["text"]["ar"]]
    for t in rep["trend_statements"]:
        texts += [t["en"], t["ar"]]
    for w in rep["warning_texts"]:
        texts += [w["en"], w["ar"]]
    texts += [s.get("summary") or "" for s in rep["segments"] if s.get("summary_source") != "excerpt"]
    hits = forbidden_hits(texts, strip)
    keys = rep.get("forbidden_keys") or []
    reasons = ([("forbidden_word", f"forbidden wording: {sorted(set(hits))}")] if hits else []) + \
              ([("forbidden_field", f"forbidden report fields: {keys}")] if keys else [])
    R("no_forbidden_content", not reasons, reasons)
    return res


def labels_for_stability(out: dict) -> dict:
    rep = out.get("report") or {}
    segs = {s["index"]: s for s in rep.get("segments", [])}
    lab = {}
    for e in rep.get("entered", []):
        s = segs.get(e["segment_index"]) if e["status"] == "detected" else None
        lab[f"{e['id']}.located"] = e["status"]
        lab[f"{e['id']}.answered"] = s["answered"] if s else None
        for k, p in enumerate(s["points"] if s else []):
            lab[f"{e['id']}.p{k + 1}"] = p["status"]
    return lab


# ---------------------------------------------------------------- reporting

def _fmt_crit(stats: dict, crit: str, results: dict, mode: str) -> str:
    vals = [results[c][mode][crit] for c in results if crit in results[c].get(mode, {})]
    applicable = [v for v in vals if v["pass"] is not None]
    passed = sum(1 for v in applicable if v["pass"])
    s = f"passed {passed} of {len(applicable)}"
    if crit == "question_location":
        ok, tot = sum(v.get("ok", 0) for v in applicable), sum(v.get("total", 0) for v in applicable)
        s += f" (questions {ok}/{tot})"
    elif crit == "answered_label":
        ok, tot = sum(v.get("ok", 0) for v in applicable), sum(v.get("total", 0) for v in applicable)
        s += f" (answers {ok}/{tot} = {100 * ok / max(tot, 1):.0f} %)"
    elif crit == "points_coverage":
        ok, tot = sum(v.get("agree", 0) for v in applicable), sum(v.get("total", 0) for v in applicable)
        s += f" (agreement {ok}/{tot} = {100 * ok / max(tot, 1):.1f} %)"
    elif crit == "behavior_changes":
        d, i = sum(v.get("detected", 0) for v in applicable), sum(v.get("intended", 0) for v in applicable)
        f, nn = sum(v.get("false_flags", 0) for v in applicable), sum(v.get("normal_answers", 0) for v in applicable)
        s += f" (changes flagged {d}/{i}; false flags on {f}/{nn} normal answers)"
    elif crit == "timestamps_inside_answer":
        s += f" ({sum(v.get('checked', 0) for v in applicable)} timestamps checked)"
    stats[(mode, crit)] = {"passed": passed, "applicable": len(applicable)}
    return s


def _fmt_crit_ar(s: str) -> str:
    rep = [("passed ", "نجحت "), (" of ", " من "), ("questions ", "الأسئلة "), ("answers ", "الإجابات "),
           ("agreement ", "الاتفاق "), ("changes flagged ", "تغيّرات مرصودة "), ("false flags on ", "تنبيهات خاطئة في "),
           (" normal answers", " إجابة عادية"), (" timestamps checked", " توقيتًا مفحوصًا"), ("labels identical", "تسميات متطابقة"),
           ("not measured", "لم يُقَس"), ("cases", "حالات"), ("runs", "تشغيلات"), ("min", "دقيقة")]
    for a, b in rep:
        s = s.replace(a, b)
    return s


def write_results(results: dict, cases: list[dict], meta: dict, stability: dict, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    modes = [m for m in ("llm", "offline") if any(m in results[c] for c in results)]
    mode_name = {"llm": "Gemini (LLM)", "offline": "Offline fallback (--no-llm)"}
    mode_name_ar = {"llm": "Gemini (نموذج لغوي)", "offline": "الوضع دون اتصال (--no-llm)"}
    stats: dict = {}
    rows = {crit: {m: _fmt_crit(stats, crit, results, m) for m in modes} for crit in CRITERIA}

    full = {}
    for m in modes:
        ok = [c for c in results if m in results[c] and all(v["pass"] is not False for v in results[c][m].values())]
        full[m] = ok
    fails = []
    for c in results:
        for m in modes:
            for crit, v in results[c].get(m, {}).items():
                if v["pass"] is False:
                    for pat, txt in v["reasons"] or [("unknown", "failed")]:
                        fails.append((c, m, crit, pat, txt))
    pattern_counts = Counter(p for _, _, _, p, _ in fails)
    case_pattern = Counter()
    for c in results:
        for m in modes:
            for p in {f[3] for f in fails if f[0] == c and f[1] == m}:
                case_pattern[p] += 1

    # timing
    t = meta.get("timing", {})
    stab = stability or {}
    time_line = t.get("line", "not measured")
    stab_line = {m: (f"{stab[m]['identical']}/{stab[m]['total']} labels identical = {100 * stab[m]['identical'] / max(stab[m]['total'], 1):.1f} % "
                     f"({stab[m]['runs']} runs × {stab[m]['cases']} cases)" if m in stab else "not measured") for m in modes}

    n_cases = len(results)
    lines = [f"# InterviewLens evaluation — {meta['timestamp']}", "",
             f"Test set: {n_cases} synthetic, clearly fictional interviews ({meta['n_ar']} Arabic / {meta['n_en']} English), "
             "generated with Windows TTS by `eval/make_cases.py` (ground truth in `eval/cases/*/truth.json`).",
             f"Pipeline: faster-whisper `{meta['whisper']}` on {meta['device']}, Gemini `{meta['gemini_model']}` "
             f"(fallback `{meta['gemini_fallback']}`), z-threshold {meta['z']}.",
             f"Gemini actually used: alignment in {meta.get('llm_align_used', '–')}, answer evaluation in {meta.get('llm_eval_used', '–')} "
             "of the cases that produced a report (otherwise the pipeline silently fell back to the offline method).", "",
             "## Results", "", "| Criterion | " + " | ".join(mode_name[m] for m in modes) + " |",
             "|---|" + "---|" * len(modes)]
    for crit in CRITERIA:
        lines.append(f"| {CRIT_NAMES[crit][0]} | " + " | ".join(rows[crit][m] for m in modes) + " |")
    lines.append("| 8. Run stability (3 runs, 5 cases) | " + " | ".join(stab_line[m] for m in modes) + " |")
    lines.append("| 9. Processing time per minute of audio (CPU) | " + " | ".join(
        (time_line if m == "llm" else t.get("offline_line", "not measured")) for m in modes) + " |")
    lines.append("| **Full success (all criteria)** | " + " | ".join(f"**{len(full[m])} of {n_cases}**" for m in modes) + " |")
    lines += ["", "Full-success cases: " + "; ".join(f"{mode_name[m]}: {', '.join(full[m]) or 'none'}" for m in modes), ""]

    lines += ["## Every failure", "", "| Case | Mode | Criterion | Reason |", "|---|---|---|---|"]
    for c, m, crit, _, txt in fails:
        lines.append(f"| {c} | {m} | {crit} | {txt.replace('|', '/')} |")
    if not fails:
        lines.append("| – | – | – | no failures |")
    lines += ["", "## Most common failure pattern", ""]
    if fails:
        top, cnt = case_pattern.most_common(1)[0]
        lines.append(f"**{top}** — appears in {cnt} case×mode combinations ({pattern_counts[top]} individual failures).")
        lines.append("")
        lines.append("| Pattern | Case×mode | Individual failures |")
        lines.append("|---|---|---|")
        for p, k in case_pattern.most_common():
            lines.append(f"| {p} | {k} | {pattern_counts[p]} |")
    else:
        lines.append("No failures.")

    # Arabic
    lines += ["", "---", "", "## النتائج (بالعربية)", "",
              f"مجموعة الاختبار: {n_cases} مقابلة اصطناعية خيالية بوضوح ({meta['n_ar']} بالعربية و{meta['n_en']} بالإنجليزية) مولّدة بتحويل النص إلى كلام في ويندوز.",
              "", "| المعيار | " + " | ".join(mode_name_ar[m] for m in modes) + " |", "|---|" + "---|" * len(modes)]
    for crit in CRITERIA:
        lines.append(f"| {CRIT_NAMES[crit][1]} | " + " | ".join(_fmt_crit_ar(rows[crit][m]) for m in modes) + " |")
    lines.append("| 8. ثبات النتائج (3 تشغيلات، 5 حالات) | " + " | ".join(_fmt_crit_ar(stab_line[m]) for m in modes) + " |")
    lines.append("| 9. زمن المعالجة لكل دقيقة صوت (معالج CPU) | " + " | ".join(
        _fmt_crit_ar(time_line if m == "llm" else t.get("offline_line", "not measured")) for m in modes) + " |")
    lines.append("| **النجاح الكامل (كل المعايير)** | " + " | ".join(f"**{len(full[m])} من {n_cases}**" for m in modes) + " |")
    if fails:
        top = case_pattern.most_common(1)[0][0]
        lines += ["", f"أكثر نمط فشل تكرارًا: **{top}** ({case_pattern[top]} حالة×وضع). القائمة الكاملة للإخفاقات وأسبابها في الجدول الإنجليزي أعلاه."]
    lines += ["", "## Notes / ملاحظات", ""] + [f"* {n}" for n in meta.get("notes", [])]
    (out_dir / "summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    with (out_dir / "details.csv").open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["case", "lang", "mode", "criterion", "pass", "reasons", "stats"])
        for case in cases:
            c = case["id"]
            for m in modes:
                for crit in CRITERIA:
                    v = results[c].get(m, {}).get(crit)
                    if v is None:
                        continue
                    st = {k: x for k, x in v.items() if k not in ("pass", "reasons", "disagreements")}
                    w.writerow([c, case["truth"]["lang"], m, crit,
                                "n/a" if v["pass"] is None else ("pass" if v["pass"] else "FAIL"),
                                " ; ".join(r[1] for r in v["reasons"]), json.dumps(st, ensure_ascii=False)])
    metrics = {"meta": meta, "stability": stability, "criteria": {f"{m}:{c}": stats[(m, c)] for (m, c) in stats},
               "full_success": {m: full[m] for m in modes}, "failure_patterns": dict(case_pattern),
               "failure_counts": dict(pattern_counts)}
    (out_dir / "metrics.json").write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    return metrics


# ---------------------------------------------------------------- main

def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-llm", action="store_true", help="offline fallback only (full pipeline without Gemini)")
    ap.add_argument("--only", help="comma-separated case id prefixes")
    ap.add_argument("--stability-cases", type=int, default=5)
    ap.add_argument("--stability-runs", type=int, default=3)
    ap.add_argument("--tag", default="", help="suffix for the results folder name")
    ap.add_argument("--dev-reuse", type=Path, help="DEV LOOP ONLY: re-score offline from the cached jobs of an earlier "
                                                   "results folder (no transcription, no Gemini, nothing written)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.WARNING, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    log.setLevel(logging.INFO)

    only = [s.strip() for s in args.only.split(",")] if args.only else None
    cases = load_cases(only)
    if not cases:
        sys.exit("No cases found. Run eval/make_cases.py first.")
    if args.dev_reuse:
        set_llm(False)
        tally: dict = {}
        for case in cases:
            prev = json.loads((args.dev_reuse / "outputs" / f"{case['id']}.json").read_text(encoding="utf-8"))
            job = next(iter(prev.values()))["job_id"]
            out = compact(job, realign_run(job)) if next(iter(prev.values())).get("report") else next(iter(prev.values()))
            res = score_case(case, out)
            for crit, v in res.items():
                t = tally.setdefault(crit, [0, 0])
                if v["pass"] is not None:
                    t[0] += bool(v["pass"])
                    t[1] += 1
            print(case["id"], {k: v.get("pct", v["pass"]) for k, v in res.items()})
            for crit, v in res.items():
                for _, txt in (v["reasons"] if v["pass"] is False else []):
                    print("   ", crit, "|", txt)
        print({k: f"{a}/{b}" for k, (a, b) in tally.items()})
        return
    missing = [c["id"] for c in cases if not c["src"].exists()]
    if missing:
        sys.exit(f"Recordings missing for {missing}. Run eval/make_cases.py first.")
    if (WORK / "data").exists():
        shutil.rmtree(WORK / "data")
    s = get_settings()
    llm_ok = bool(GEMINI_KEY.strip()) and not args.no_llm
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    out_dir = EVAL / "results" / (ts + (f"-{args.tag}" if args.tag else ""))
    (out_dir / "outputs").mkdir(parents=True, exist_ok=True)

    results: dict = {c["id"]: {} for c in cases}
    outputs: dict = {c["id"]: {} for c in cases}
    jobs: dict = {}
    first_mode = "llm" if llm_ok else "offline"

    # pass 1: full pipeline
    set_llm(first_mode == "llm")
    for case in cases:
        log.info("[%s] full pipeline (%s)…", case["id"], first_mode)
        job, info = full_run(case)
        jobs[case["id"]] = job
        out = compact(job, info)
        outputs[case["id"]][first_mode] = out
        results[case["id"]][first_mode] = score_case(case, out)
        log.info("[%s] %.0fs %s", case["id"], info["elapsed_s"], info["error"] or "ok")

    # pass 2: offline re-analysis from cached features
    if first_mode == "llm":
        set_llm(False)
        for case in cases:
            job = jobs[case["id"]]
            if outputs[case["id"]]["llm"].get("report") is None:  # error case: re-run the (instant) full pipeline
                job2, info = full_run(case)
                out = compact(job2, info)
            else:
                out = compact(job, realign_run(job))
            outputs[case["id"]]["offline"] = out
            results[case["id"]]["offline"] = score_case(case, out)
            log.info("[%s] offline re-analysis %s", case["id"], out.get("error") or "ok")

    # pass 3: stability
    stability: dict = {}
    ok_cases = [c for c in cases if outputs[c["id"]][first_mode].get("report")][: args.stability_cases]
    for mode in (["llm", "offline"] if first_mode == "llm" else ["offline"]):
        set_llm(mode == "llm")
        ident, total, used = 0, 0, 0
        for case in ok_cases:
            runs = []
            for _ in range(args.stability_runs):
                o = compact(jobs[case["id"]], realign_run(jobs[case["id"]]))
                runs.append(labels_for_stability(o))
                used += (o.get("report") or {}).get("analysis_source") == "gemini"
            keys = set().union(*runs)
            total += len(keys)
            ident += sum(1 for k in keys if len({r.get(k) for r in runs}) == 1)
        stability[mode] = {"identical": ident, "total": total, "runs": args.stability_runs, "cases": len(ok_cases),
                           "gemini_runs": used}
        log.info("stability %s: %d/%d", mode, ident, total)
    set_llm(True)

    # timing (criterion 9)
    rows = []
    for case in cases:
        o = outputs[case["id"]][first_mode]
        dur = case["truth"].get("duration_s")
        if o.get("report") and dur:
            rows.append((case["id"], o["elapsed_s"], dur / 60.0, o.get("stages", {})))
    timing = {}
    if rows:
        per_min = [e / m for _, e, m, _ in rows]
        tot_e, tot_m = sum(e for _, e, _, _ in rows), sum(m for _, _, m, _ in rows)
        stage_tot = Counter()
        for *_, st in rows:
            stage_tot.update(st)
        heavy = ", ".join(f"{k} {100 * v / tot_e:.0f} %" for k, v in stage_tot.most_common(3))
        timing = {"overall_s_per_audio_min": round(tot_e / tot_m, 1), "median_s_per_audio_min": round(statistics.median(per_min), 1),
                  "audio_minutes": round(tot_m, 1), "processing_minutes": round(tot_e / 60, 1),
                  "stage_seconds": {k: round(v, 1) for k, v in stage_tot.items()},
                  "line": f"{tot_e / tot_m:.1f} s per audio min overall (median {statistics.median(per_min):.1f}; "
                          f"{tot_m:.1f} min audio in {tot_e / 60:.1f} min; heaviest: {heavy})"}
        if first_mode == "llm":
            re_e = [outputs[c][ "offline"]["elapsed_s"] for c, *_ in rows if "offline" in outputs[c]]
            if re_e:
                timing["offline_line"] = (f"re-analysis only (alignment + evaluation + report from cached features): "
                                          f"{sum(re_e) / tot_m:.1f} s per audio min")

    def used(kind):
        rep_cases = [c for c in cases if outputs[c["id"]][first_mode].get("report")]
        if first_mode != "llm":
            return "0 (offline run)"
        if kind == "align":
            k = sum(outputs[c["id"]]["llm"].get("align_source") == "gemini" for c in rep_cases)
        else:
            k = sum(outputs[c["id"]]["llm"]["report"]["analysis_source"] == "gemini" for c in rep_cases)
        return f"{k}/{len(rep_cases)}"

    import ctranslate2

    meta = {"timestamp": ts, "n_ar": sum(c["truth"]["lang"] == "ar" for c in cases),
            "n_en": sum(c["truth"]["lang"] == "en" for c in cases), "whisper": s.whisper_model,
            "device": "GPU" if ctranslate2.get_cuda_device_count() else "CPU (no CUDA device)",
            "gemini_model": s.gemini_model, "gemini_fallback": s.gemini_fallback_model, "z": s.z_threshold,
            "llm_align_used": used("align"), "llm_eval_used": used("eval"), "timing": timing,
            "notes": [
                "Offline mode re-uses the transcript, VAD and audio/video features computed in the Gemini run (they never use "
                "the LLM); only question alignment, answer evaluation, change detection and the report are re-run.",
                "Stability (8) re-runs alignment + answer evaluation 3 times on the first 5 cases with a report; labels = "
                "located/not, answered, and each expected-point status per entered question.",
                "Processing time (9) is the wall-clock time of the full Gemini-mode pipeline per case divided by the audio "
                "length; it includes Gemini network latency and, for the first case, model loading.",
                "Behavioral changes (5): long_silence→silence flag, fillers→filler flag, fast_speech→speech-rate flag, "
                "very_short/very_long→answer-length flag or the too_short/too_long content note. A false flag = any metric "
                "flag on an answer without an intentional change.",
                "Timestamps (6): observation, expected-point evidence and follow-up evidence times must fall between the end "
                "of the true question and the end of the true answer (±0.5 s).",
                "Forbidden content (7): English + Arabic keyword check over all generated report text (observations, follow-ups, "
                "trends, warnings, Gemini summaries) after removing the question texts and the fixed disclaimer; plus no "
                "score/rank/hire fields in the report.",
                "The recordings are TTS voices with a static image, so video indicators (movement) cannot be evaluated here.",
            ]}
    for c in cases:
        (out_dir / "outputs" / f"{c['id']}.json").write_text(json.dumps(outputs[c["id"]], ensure_ascii=False, indent=1),
                                                            encoding="utf-8")
    m = write_results(results, cases, meta, stability, out_dir)
    print((out_dir / "summary.md").read_text(encoding="utf-8"))
    print(f"\nResults: {out_dir}")
    return m


if __name__ == "__main__":
    main()

"""Report assembly for the company evaluator + deterministic, evidence-based templates (Arabic / English).

Observation, trend and follow-up texts are generated from templates (no LLM) so every
sentence is traceable to measured numbers compared with the candidate's own baseline.
Wording describes observable patterns only — never honesty, emotion, confidence,
personality or suitability — and the report never contains a score, a ranking or a
hire / no-hire recommendation. The final decision belongs to the human evaluator.
"""
from __future__ import annotations

import html
import time

from .change_detection import METRIC_SPECS, ORG_SCORE, analyze, spec
from .text_utils import mmss

REPORT_VERSION = 2

DISCLAIMER = {
    "en": "InterviewLens organizes observable evidence to support the evaluator's review. It does not judge honesty or personality and does not make hiring decisions.",
    "ar": "ينظّم InterviewLens الأدلة الملحوظة لدعم مراجعة المقيّم. ولا يحكم على الصدق أو الشخصية ولا يتخذ قرارات التوظيف.",
}

METRIC_NAMES = {
    "speech_rate_wpm": ("Speech rate", "معدل الكلام"),
    "silence_before_s": ("Silence before reply", "الصمت قبل الرد"),
    "pauses_per_min": ("Pauses per minute", "التوقفات في الدقيقة"),
    "fillers_per_100_words": ("Filler words per 100 words", "كلمات الحشو لكل 100 كلمة"),
    "answer_duration_s": ("Answer length (s)", "مدة الإجابة (ث)"),
    "loudness_mean_db": ("Voice level", "مستوى الصوت"),
    "loudness_var": ("Voice level variation", "تغيّر مستوى الصوت"),
    "pitch_var": ("Pitch variation", "تنوّع طبقة الصوت"),
    "head_movement": ("Head movement", "حركة الرأس"),
    "posture_shift_per_min": ("Posture shifts per minute", "تغيّرات الجلسة في الدقيقة"),
    "repetitive_movement_per_min": ("Repeated movement peaks per minute", "قمم الحركة المتكررة في الدقيقة"),
    "organization_score": ("Answer organization (0–2)", "تنظيم الإجابة (0–2)"),
}
QTYPE_NAMES = {"personal": ("personal", "الشخصية"), "technical": ("technical", "التقنية"),
               "behavioral": ("behavioral", "السلوكية"), "other": ("other", "الأخرى")}
MATCH_FROM_ANSWERED = {"yes": "answered", "partial": "partial", "no": "not_answered"}


def fmt(metric: str, v: float | None) -> str:
    if v is None:
        return "–"
    if metric in ("speech_rate_wpm", "answer_duration_s"):
        return f"{v:.0f}"
    if metric == "head_movement":
        return f"{v:.2f}"
    return f"{v:.1f}"


# (metric, direction) -> (en, ar). {v} value, {b} the candidate's baseline (pre-formatted).
TEMPLATES: dict[tuple[str, str], tuple[str, str]] = {
    ("silence_before_s", "higher"): ("Silence before answering was longer ({v} s vs. the candidate's typical {b} s).",
                                     "كان الصمت قبل الإجابة أطول ({v} ث مقارنةً بمعدل المرشح المعتاد {b} ث)."),
    ("silence_before_s", "lower"): ("The candidate started answering sooner than usual ({v} s vs. {b} s).",
                                    "بدأ المرشح الإجابة أسرع من المعتاد ({v} ث مقابل {b} ث)."),
    ("speech_rate_wpm", "higher"): ("Speech was faster than the candidate's usual pace ({v} vs. {b} words/min).",
                                    "كان الكلام أسرع من معدل المرشح المعتاد ({v} مقابل {b} كلمة/دقيقة)."),
    ("speech_rate_wpm", "lower"): ("Speech was slower than the candidate's usual pace ({v} vs. {b} words/min).",
                                   "كان الكلام أبطأ من معدل المرشح المعتاد ({v} مقابل {b} كلمة/دقيقة)."),
    ("fillers_per_100_words", "higher"): ("Filler words were more frequent ({v} vs. {b} per 100 words).",
                                          "كانت كلمات الحشو أكثر تكرارًا ({v} مقابل {b} لكل 100 كلمة)."),
    ("fillers_per_100_words", "lower"): ("Filler words were less frequent than usual ({v} vs. {b} per 100 words).",
                                         "كانت كلمات الحشو أقل من المعتاد ({v} مقابل {b} لكل 100 كلمة)."),
    ("pauses_per_min", "higher"): ("There were more pauses inside the answer ({v} vs. {b} per minute).",
                                   "كانت التوقفات داخل الإجابة أكثر ({v} مقابل {b} في الدقيقة)."),
    ("pauses_per_min", "lower"): ("There were fewer pauses inside the answer ({v} vs. {b} per minute).",
                                  "كانت التوقفات داخل الإجابة أقل ({v} مقابل {b} في الدقيقة)."),
    ("answer_duration_s", "higher"): ("This answer was longer than the candidate's other answers ({v} s vs. {b} s).",
                                      "كانت هذه الإجابة أطول من إجابات المرشح الأخرى ({v} ث مقابل {b} ث)."),
    ("answer_duration_s", "lower"): ("This answer was shorter than the candidate's other answers ({v} s vs. {b} s).",
                                     "كانت هذه الإجابة أقصر من إجابات المرشح الأخرى ({v} ث مقابل {b} ث)."),
    ("loudness_mean_db", "higher"): ("Voice level was louder than in the candidate's other answers ({v} vs. {b} dB).",
                                     "كان مستوى الصوت أعلى من إجابات المرشح الأخرى ({v} مقابل {b} ديسيبل)."),
    ("loudness_mean_db", "lower"): ("Voice level was quieter than in the candidate's other answers ({v} vs. {b} dB).",
                                    "كان مستوى الصوت أخفض من إجابات المرشح الأخرى ({v} مقابل {b} ديسيبل)."),
    ("loudness_var", "higher"): ("Voice level varied more than usual ({v} vs. {b} dB spread).",
                                 "تغيّر مستوى الصوت أكثر من المعتاد ({v} مقابل {b} ديسيبل)."),
    ("loudness_var", "lower"): ("Voice level was more even than usual ({v} vs. {b} dB spread).",
                                "كان مستوى الصوت أكثر ثباتًا من المعتاد ({v} مقابل {b} ديسيبل)."),
    ("pitch_var", "higher"): ("Pitch varied more than usual ({v} vs. {b} semitones).",
                              "تنوّعت طبقة الصوت أكثر من المعتاد ({v} مقابل {b} نصف نغمة)."),
    ("pitch_var", "lower"): ("Pitch was flatter than usual ({v} vs. {b} semitones).",
                             "كانت طبقة الصوت أقل تنوعًا من المعتاد ({v} مقابل {b} نصف نغمة)."),
    ("head_movement", "higher"): ("Head movement increased ({v} vs. {b}).", "زادت حركة الرأس ({v} مقابل {b})."),
    ("head_movement", "lower"): ("Head movement decreased ({v} vs. {b}).", "قلّت حركة الرأس ({v} مقابل {b})."),
    ("posture_shift_per_min", "higher"): ("More posture shifts were observed ({v} vs. {b} per minute).",
                                          "لوحظت تغيّرات أكثر في وضعية الجلوس ({v} مقابل {b} في الدقيقة)."),
    ("posture_shift_per_min", "lower"): ("Fewer posture shifts were observed ({v} vs. {b} per minute).",
                                         "لوحظت تغيّرات أقل في وضعية الجلوس ({v} مقابل {b} في الدقيقة)."),
    ("repetitive_movement_per_min", "higher"): ("More repeated movement peaks (head/hands) were observed ({v} vs. {b} per minute).",
                                                "لوحظت قمم حركة متكررة أكثر (الرأس/اليدين) ({v} مقابل {b} في الدقيقة)."),
    ("repetitive_movement_per_min", "lower"): ("Fewer repeated movement peaks were observed ({v} vs. {b} per minute).",
                                               "لوحظت قمم حركة متكررة أقل ({v} مقابل {b} في الدقيقة)."),
}
CONTENT_TEMPLATES = {
    "no_answer": ("No answer was detected: the next question followed directly.", "لم تُكتشف إجابة: تلاه السؤال التالي مباشرة."),
    "answered_no": ("The answer did not appear to address the question directly.", "لم تبدُ الإجابة متعلقة بالسؤال بشكل مباشر."),
    "answered_partial": ("The answer addressed the question only partially.", "تناولت الإجابة السؤال بشكل جزئي."),
    "off_topic": ("Part of the answer moved away from the question's topic.", "ابتعد جزء من الإجابة عن موضوع السؤال."),
    "no_example": ("The answer did not include a specific example of a real situation.", "لم تتضمن الإجابة مثالًا محددًا من موقف حقيقي."),
    "points_missing": ("Expected points not covered: {points}.", "نقاط متوقعة لم تُغطَّ: {points}."),
    "too_short": ("The answer was quite short ({wc} words).", "كانت الإجابة قصيرة جدًا ({wc} كلمة)."),
    "too_long": ("The answer was long ({dur} s).", "كانت الإجابة طويلة ({dur} ث)."),
    "fragmented": ("The answer structure was fragmented (restarts, pauses or fillers broke the flow).", "كان هيكل الإجابة متقطعًا (إعادة بدء أو توقفات أو كلمات حشو قطعت التسلسل)."),
}
COMPARE_SUFFIX = ("Compared with the candidate's other answers.", "مقارنةً بإجابات المرشح الأخرى.")

# Suggestions for the evaluator (what to review / ask next) — never a verdict.
FOLLOWUP_TEMPLATES = {
    "points_missing": ("For \"{q}\", the expected points {points} were not covered; consider asking about them in a follow-up.",
                       "في سؤال \"{q}\" لم تُغطَّ النقاط المتوقعة {points}؛ يمكنك السؤال عنها في سؤال متابعة."),
    "no_example": ("Consider a follow-up asking for one specific example for \"{q}\" (situation, action, result).",
                   "يمكنك طرح سؤال متابعة يطلب مثالًا محددًا لسؤال \"{q}\" (الموقف، الإجراء، النتيجة)."),
    "answered": ("\"{q}\" was addressed only partially; rephrasing the question in a follow-up may help.",
                 "تمت الإجابة عن \"{q}\" بشكل جزئي؛ قد تفيد إعادة صياغة السؤال في سؤال متابعة."),
    "too_short": ("The answer to \"{q}\" was short; a follow-up could ask for more detail.",
                  "كانت إجابة \"{q}\" قصيرة؛ يمكن طلب مزيد من التفاصيل في سؤال متابعة."),
    "pattern": ("Review the moment in \"{q}\" where the candidate's response pattern changed ({what}).",
                "راجع اللحظة في \"{q}\" التي تغيّر فيها نمط استجابة المرشح ({what})."),
    "no_answer": ("No answer was detected after \"{q}\"; check the recording or ask it again.",
                  "لم تُكتشف إجابة بعد سؤال \"{q}\"؛ راجع التسجيل أو أعد طرح السؤال."),
    "not_detected": ("\"{q}\" was not detected in the recording (it may still have been asked); check the recording, or place it manually.",
                     "لم يُكتشف سؤال \"{q}\" في التسجيل (قد يكون طُرح رغم ذلك)؛ راجع التسجيل، أو حدّده يدويًا."),
}

WARNINGS = {
    "audio_only": ("Audio-only recording: body-language indicators are not available.", "تسجيل صوتي فقط: مؤشرات لغة الجسد غير متاحة."),
    "short_recording": ("Very short recording: analysis accuracy may be lower.", "تسجيل قصير جدًا: قد تكون دقة التحليل أقل."),
    "poor_audio": ("Speech recognition confidence is low (poor audio?): analysis accuracy may be lower.", "ثقة التعرف على الكلام منخفضة (جودة صوت ضعيفة؟): قد تكون دقة التحليل أقل."),
    "no_questions": ("No questions were located. Use \"Edit segments\" to mark questions and answers manually.", "لم يتم تحديد أي سؤال. استخدم \"تعديل المقاطع\" لتحديد الأسئلة والإجابات يدويًا."),
    "not_detected": ("{n} entered question(s) were not detected in the recording. This does not mean they were not asked (the transcript or the matching may have missed them); place them manually in \"Edit segments\" if they were asked.", "لم يُكتشف {n} من الأسئلة المُدخلة في التسجيل. هذا لا يعني أنها لم تُطرح (قد يكون التفريغ أو المطابقة أخطأ)؛ حدّدها يدويًا في \"تعديل المقاطع\" إذا كانت قد طُرحت."),
    "needs_review": ("{n} question match(es) are uncertain (weak match, a close alternative, or asked out of order) and need review before relying on them.", "{n} من مطابقات الأسئلة غير مؤكدة (تطابق ضعيف أو بديل قريب أو طُرح بترتيب مختلف) وتحتاج إلى مراجعة قبل الاعتماد عليها."),
    "no_answer": ("No answer was detected after {n} question(s): the next question followed directly. Nothing was analyzed for them.", "لم تُكتشف إجابة بعد {n} من الأسئلة: تلاه السؤال التالي مباشرة، ولم يُحلَّل شيء لها."),
    "few_answers": ("Fewer than 3 answers: comparison with the candidate's own baseline is limited.", "أقل من 3 إجابات: المقارنة مع معدل المرشح الشخصي محدودة."),
    "offline_mode": ("Offline analysis mode (no Gemini key): question matching and content labels use simpler methods.", "وضع التحليل دون اتصال (بدون مفتاح Gemini): مطابقة الأسئلة وتصنيف المحتوى يعتمدان على طرق أبسط."),
    "no_video_detected": ("No person could be tracked in the video: body-language indicators are not available.", "تعذّر تتبّع الشخص في الفيديو: مؤشرات لغة الجسد غير متاحة."),
}

EXAMPLE_HINTS = ["example", "time when", "situation", "a time", "describe a time", "مثال", "موقف", "مره", "تجربه"]


def _bi(pair: tuple[str, str], **kw) -> dict:
    return {"en": pair[0].format(**kw), "ar": pair[1].format(**kw)}


def _needs_example(question: str, qtype: str) -> bool:
    ql = question.lower()
    return qtype == "behavioral" or any(h in ql for h in EXAMPLE_HINTS)


def _missing_points(q: dict) -> list[str]:
    if (q.get("content") or {}).get("no_answer_detected"):
        return []
    return [p["point"] for p in (q.get("content") or {}).get("points", []) if p.get("status") == "not_covered"]


def content_issues(q: dict) -> list[str]:
    c = q.get("content") or {}
    if c.get("no_answer_detected"):
        return ["no_answer"]
    issues = []
    if c.get("answered") == "no":
        issues.append("answered_no")
    elif c.get("answered") == "partial":
        issues.append("answered_partial")
    if c.get("off_topic"):
        issues.append("off_topic")
    if c.get("has_example") is False and _needs_example(q.get("question_text", ""), c.get("question_type", "other")):
        issues.append("no_example")
    if _missing_points(q):
        issues.append("points_missing")
    if c.get("length_label") == "too_short":
        issues.append("too_short")
    elif c.get("length_label") == "too_long" and "answer_duration_s" not in (q.get("flags") or {}):
        issues.append("too_long")
    if c.get("organization") == "fragmented":
        issues.append("fragmented")
    return issues


def _observation_time(q: dict) -> float:
    m, flags = q["metrics"], q.get("flags", {})
    if "silence_before_s" in flags:
        return q["q_end"]
    if "fillers_per_100_words" in flags and m.get("filler_times"):
        from .answer_analysis import densest_cluster_start

        t = densest_cluster_start(m["filler_times"])
        if t is not None:
            return t
    if "pauses_per_min" in flags and m.get("longest_pause"):
        return m["longest_pause"][0]
    return m.get("answer_onset_s") or q["a_start"]


def table_labels(q: dict) -> dict:
    ind = q.get("indicators", {})
    c = q.get("content") or {}
    rate = {"up": "faster", "down": "slower", "same": "typical"}.get(ind.get("speech_rate_wpm", "na"), "na")
    if c.get("organization") == "fragmented":
        pattern = "fragmented"
    elif c.get("length_label") == "too_short":
        pattern = "short"
    elif c.get("length_label") == "too_long" or ind.get("answer_duration_s") == "up":
        pattern = "very_detailed"
    elif c.get("organization") == "organized":
        pattern = "organized"
    else:
        pattern = "somewhat_organized"
    return {"speech_rate": rate, "answer_pattern": pattern}


def _points_text(points: list[str], n: int = 3) -> str:
    shown = [f"“{p}”" for p in points[:n]]
    return ", ".join(shown) + (" …" if len(points) > n else "")


def build_observations(questions: list[dict], baseline: dict) -> list[dict]:
    obs = []
    order = list(METRIC_SPECS)
    for q in questions:
        flags = q.get("flags", {})
        issues = content_issues(q)
        if not flags and not issues:
            continue
        evidence, sentences_en, sentences_ar = [], [], []
        # Speech/timing first, then voice, then movement (same order as METRIC_SPECS); ties by |z|.
        for metric, direction in sorted(flags.items(), key=lambda kv: (order.index(kv[0]) if kv[0] in order else 99,
                                                                      -abs(q["z"].get(kv[0]) or 0))):
            v, b = q["metrics"].get(metric), baseline.get(metric)
            evidence.append({"metric": metric, "value": v, "baseline": b, "z": q["z"].get(metric),
                             "direction": direction, "diff": None if v is None or b is None else round(v - b, 3)})
            t = TEMPLATES.get((metric, direction))
            if t:
                txt = _bi(t, v=fmt(metric, v), b=fmt(metric, b))
                sentences_en.append(txt["en"])
                sentences_ar.append(txt["ar"])
        for issue in issues:
            txt = _bi(CONTENT_TEMPLATES[issue], wc=q["metrics"].get("word_count") or 0,
                      dur=f"{q['metrics'].get('answer_duration_s') or 0:.0f}", points=_points_text(_missing_points(q)))
            sentences_en.append(txt["en"])
            sentences_ar.append(txt["ar"])
        if flags:
            sentences_en.append(COMPARE_SUFFIX[0])
            sentences_ar.append(COMPARE_SUFFIX[1])
        max_z = max([abs(q["z"].get(m) or 0) for m in flags] or [0])
        severity = "high" if max_z >= 3 or len(flags) + len(issues) >= 3 else "medium" if flags else "low"
        ts = float(_observation_time(q))
        obs.append({
            "id": f"obs-{q['index']}",
            "question_index": q["index"],
            "question_id": q.get("question_id"),
            "question_title": q.get("question_title") or q.get("question_text", ""),
            "timestamp_s": round(ts, 2),
            "timestamp": mmss(ts),
            "severity": severity,
            "evidence": evidence,
            "content_flags": issues,
            "text": {"en": " ".join(sentences_en), "ar": " ".join(sentences_ar)},
        })
    return obs


def _short(text: str, n: int = 60) -> str:
    return text if len(text) <= n else text[: n - 1] + "…"


def build_followups(questions: list[dict], baseline: dict, entered: list[dict]) -> list[dict]:
    """Suggestions for the evaluator, each linked to evidence (question + timestamp). Stored under ``tips``."""
    items: list[dict] = []

    def add(key, tpl, q, ev, **kw):
        items.append({"id": f"fu-{len(items)}", "key": key, "question_index": q.get("index") if q else None,
                      "question_id": (q or {}).get("question_id"),
                      "text": _bi(tpl, q=_short((q or {}).get("question_title") or (q or {}).get("question_text", "")), **kw),
                      "evidence": ev})

    for q in questions:
        t0 = q["metrics"].get("answer_onset_s") or q["a_start"]
        ev0 = [{"question_index": q["index"], "timestamp_s": round(t0, 2), "timestamp": mmss(t0),
                "metric": "answer", "value": None, "baseline": None}]
        issues = content_issues(q)
        missing = _missing_points(q)
        if "no_answer" in issues:
            add("no_answer", FOLLOWUP_TEMPLATES["no_answer"], q, ev0)
            continue
        if missing:
            add("points_missing", FOLLOWUP_TEMPLATES["points_missing"], q, ev0, points=_points_text(missing))
        elif "no_example" in issues:
            add("no_example", FOLLOWUP_TEMPLATES["no_example"], q, ev0)
        if not missing and ("answered_partial" in issues or "answered_no" in issues or "off_topic" in issues):
            add("answered", FOLLOWUP_TEMPLATES["answered"], q, ev0)
        elif "too_short" in issues and not missing:
            add("too_short", FOLLOWUP_TEMPLATES["too_short"], q, ev0)
        flags = q.get("flags") or {}
        if flags:
            ts = _observation_time(q)
            names_en = ", ".join(METRIC_NAMES[m][0].lower() for m in list(flags)[:3])
            names_ar = "، ".join(METRIC_NAMES[m][1] for m in list(flags)[:3])
            ev = [{"question_index": q["index"], "timestamp_s": round(ts, 2), "timestamp": mmss(ts), "metric": m,
                   "value": q["metrics"].get(m), "baseline": baseline.get(m)} for m in flags]
            title = _short(q.get("question_title") or q.get("question_text", ""))
            items.append({"id": f"fu-{len(items)}", "key": "pattern", "question_index": q["index"],
                          "question_id": q.get("question_id"),
                          "text": {"en": FOLLOWUP_TEMPLATES["pattern"][0].format(q=title, what=names_en),
                                   "ar": FOLLOWUP_TEMPLATES["pattern"][1].format(q=title, what=names_ar)},
                          "evidence": ev})
    for e in entered:
        if e["status"] == "not_detected":
            add("not_detected", FOLLOWUP_TEMPLATES["not_detected"], {"question_title": e["text"], "question_id": e["id"]}, [])
    return items


def trend_statements(trends: dict) -> list[dict]:
    out = []
    for p in trends.get("progression", []):
        en, ar = METRIC_NAMES[p["metric"]]
        inc = p["direction"] == "increase"
        out.append({"kind": "progression", "metric": p["metric"], "text": {
            "en": f"{en} tended to {'increase' if inc else 'decrease'} as the interview progressed "
                  f"(from {fmt(p['metric'], p['first'])} to {fmt(p['metric'], p['last'])}, Spearman ρ = {p['rho']}).",
            "ar": f"اتجه {ar} إلى {'الارتفاع' if inc else 'الانخفاض'} مع تقدّم المقابلة "
                  f"(من {fmt(p['metric'], p['first'])} إلى {fmt(p['metric'], p['last'])}، ρ = {p['rho']})."}})
    sve = trends.get("start_vs_end") or {}
    for r in sve.get("metrics", []):
        if r["changed"] and not any(p["metric"] == r["metric"] for p in trends.get("progression", [])):
            en, ar = METRIC_NAMES[r["metric"]]
            out.append({"kind": "start_vs_end", "metric": r["metric"], "text": {
                "en": f"{en}: {fmt(r['metric'], r['first'])} in the first third vs. {fmt(r['metric'], r['last'])} in the last third.",
                "ar": f"{ar}: {fmt(r['metric'], r['first'])} في الثلث الأول مقابل {fmt(r['metric'], r['last'])} في الثلث الأخير."}})
    for c in trends.get("type_comparisons", []):
        en, ar = METRIC_NAMES[c["metric"]]
        ta, tb = QTYPE_NAMES[c["type_a"]], QTYPE_NAMES[c["type_b"]]
        out.append({"kind": "question_type", "metric": c["metric"], "text": {
            "en": f"{en} differed between {ta[0]} and {tb[0]} questions ({fmt(c['metric'], c['a'])} vs. {fmt(c['metric'], c['b'])}).",
            "ar": f"اختلف {ar} بين الأسئلة {ta[1]} و{tb[1]} ({fmt(c['metric'], c['a'])} مقابل {fmt(c['metric'], c['b'])})."}})
    if not out:
        out.append({"kind": "none", "metric": None, "text": {"en": "No clear change across the interview.",
                                                             "ar": "لا يوجد تغيّر واضح على مدار المقابلة."}})
    return out


def match_log(entered: list[dict], questions: list[dict]) -> list[dict]:
    """One row per entered question: what it was matched to, how sure, and by which method (for diagnosis)."""
    by_index = {q["index"]: q for q in questions}
    rows = []
    for e in entered:
        q = by_index.get(e.get("segment_index")) if e.get("segment_index") is not None else None
        m = (q or {}).get("match") or {}
        rows.append({"question_id": e["id"], "question_text": e["text"],
                     "matched_text": (q or {}).get("spoken_text", ""),
                     "q_start": (q or {}).get("q_start"), "q_end": (q or {}).get("q_end"),
                     "a_start": (q or {}).get("a_start"), "a_end": (q or {}).get("a_end"),
                     "answer_detected": (q or {}).get("answer_detected"),
                     "score": m.get("score"), "margin": m.get("margin"), "confidence": m.get("confidence"),
                     "source": m.get("source"), "status": m.get("status", "not_detected"),
                     "out_of_order": m.get("out_of_order", False), "speaker_verified": m.get("speaker_verified", False)})
    return rows


def build_report(*, job_id: str, media: dict, transcript: dict, segments: list[dict], metrics: list[dict],
                 content: list[dict], source: str, z_threshold: float = 1.5, video_tracked: bool = True,
                 llm_configured: bool = False, interview: dict | None = None,
                 not_detected: list[str] | None = None) -> dict:
    questions = []
    for seg, m, c in zip(segments, metrics, content):
        q = dict(seg)
        q["metrics"] = m
        q["content"] = c
        q.setdefault("question_id", None)
        q.setdefault("source", "detected")
        q["match_status"] = ("no_answer" if (c or {}).get("no_answer_detected")
                             else MATCH_FROM_ANSWERED.get((c or {}).get("answered", ""), "partial"))
        q["needs_review"] = (q.get("match") or {}).get("status") == "needs_review"
        pts = (c or {}).get("points") or []
        q["points_covered"] = sum(1 for p in pts if p.get("status") == "covered")
        q["points_partial"] = sum(1 for p in pts if p.get("status") == "partial")
        q["points_total"] = len(pts)
        questions.append(q)
    cd = analyze(questions, z_threshold)
    for q, pq in zip(questions, cd["per_question"]):
        q["z"], q["flags"], q["indicators"] = pq["z"], pq["flags"], pq["indicators"]
        q["labels"] = table_labels(q)
        q["organization_score"] = ORG_SCORE.get((q["content"] or {}).get("organization", ""))
    baseline = cd["baseline"]
    observations = build_observations(questions, baseline)

    # Entered questions in the company's order, with where (and whether) they were found.
    by_qid = {q["question_id"]: q for q in questions if q.get("question_id")}
    entered = []
    for e in (interview or {}).get("questions", []):
        q = by_qid.get(e["id"])
        entered.append({**e, "status": "detected" if q else "not_detected",
                        "match": (q or {}).get("match") or {"status": "not_detected"},
                        "segment_index": q["index"] if q else None,
                        "match_status": q["match_status"] if q else "not_detected"})
    missing = not_detected if not_detected is not None else [e["id"] for e in entered if e["status"] == "not_detected"]
    followups = build_followups(questions, baseline, entered)

    warnings: list[dict] = []
    duration = media.get("duration_s", 0)

    def warn(code: str, **kw):
        warnings.append({"code": code, "text": _bi(WARNINGS[code], **kw)})

    if not media.get("has_video"):
        warn("audio_only")
    elif not video_tracked:
        warn("no_video_detected")
    if duration < 60:
        warn("short_recording")
    mp = transcript.get("mean_word_probability")
    if not transcript.get("words") or (mp is not None and mp < 0.6):
        warn("poor_audio")
    if not segments:
        warn("no_questions")
    elif len(segments) < 3:
        warn("few_answers")
    if missing and segments:
        warn("not_detected", n=len(missing))
    review = [q for q in questions if q.get("needs_review")]
    if review:
        warn("needs_review", n=len(review))
    no_answer = [q for q in questions if q["match_status"] == "no_answer"]
    if no_answer:
        warn("no_answer", n=len(no_answer))
    if source == "heuristic" and not llm_configured:
        warn("offline_mode")

    iv = None
    if interview:
        iv = {k: interview.get(k) for k in ("id", "job_title", "language", "candidate_label", "criteria", "created_at")}
    return {
        "version": REPORT_VERSION,
        "job_id": job_id,
        "created_at": time.time(),
        "language": transcript.get("language"),
        "duration_s": duration,
        "has_video": bool(media.get("has_video")),
        "analysis_source": source,
        "z_threshold": z_threshold,
        "disclaimer": DISCLAIMER,
        "interview": iv,
        "entered_questions": entered,
        "not_detected": missing,
        "needs_review_count": len(review),
        "speaker_roles_verified": any((q.get("match") or {}).get("speaker_verified") for q in questions),
        "match_log": match_log(entered, questions),
        "warnings": warnings,
        "metric_specs": {k: {**spec(k), "name": {"en": v[0], "ar": v[1]}} for k, v in METRIC_NAMES.items()},
        "baseline": baseline,
        "questions": questions,
        "observations": observations,
        "trends": {**cd["trends"], "statements": trend_statements(cd["trends"])},
        "tips": followups,
        "transcript": {"language": transcript.get("language"),
                       "words": [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in transcript.get("words", [])]},
    }


# ---------------------------------------------------------------- HTML export

DECISION_NAMES = {"advance": ("Advance", "تقدّم للمرحلة التالية"), "hold": ("Hold", "تعليق"),
                  "reject": ("Reject", "رفض"), "undecided": ("Undecided", "لم يُحسم")}
STATUS_NAMES = {"answered": ("answered", "تمت الإجابة"), "partial": ("partially", "جزئيًا"),
                "not_answered": ("not answered", "لم تتم الإجابة"), "not_detected": ("not detected", "لم يُكتشف"),
                "no_answer": ("no answer detected", "لم تُكتشف إجابة"),
                "covered": ("covered", "مغطّاة"), "not_covered": ("not covered", "غير مغطّاة")}


def render_html(report: dict, lang: str = "en", notes: dict | None = None) -> str:
    lang = "ar" if lang == "ar" else "en"
    rtl = lang == "ar"
    L = (lambda en, ar: ar if rtl else en)
    S = (lambda key: STATUS_NAMES.get(key, (key, key))[1 if rtl else 0])
    e = html.escape
    notes = notes or {}
    per_q_notes = notes.get("per_question") or {}
    qs = report["questions"]
    rows = []
    for q in qs:
        m = q["metrics"]
        lab = q.get("labels", {})
        pts = f"{q.get('points_covered', 0)}/{q.get('points_total', 0)}" if q.get("points_total") else "–"
        rows.append(
            f"<tr><td>{mmss(q['q_start'])}</td><td>{e(q.get('question_title') or q['question_text'])}</td>"
            f"<td>{S(q.get('match_status', ''))}</td><td>{pts}</td>"
            f"<td>{fmt('silence_before_s', m.get('silence_before_s'))} s</td>"
            f"<td>{fmt('speech_rate_wpm', m.get('speech_rate_wpm'))} ({e(lab.get('speech_rate', ''))})</td>"
            f"<td>{e(lab.get('answer_pattern', '').replace('_', ' '))}</td></tr>")
    cards = []
    order = report.get("entered_questions") or []
    seen = set()
    for eq in order:
        if eq["status"] == "not_detected":
            cards.append(f"<div class='card'><b>{e(eq['text'])}</b><p>{S('not_detected')}</p></div>")
            continue
        seen.add(eq["segment_index"])
        cards.append(_card_html(qs[eq["segment_index"]], report, lang, per_q_notes, S))
    for q in qs:
        if q["index"] not in seen:
            cards.append(_card_html(q, report, lang, per_q_notes, S))
    trends = "".join(f"<li>{e(s['text'][lang])}</li>" for s in report["trends"]["statements"])
    fus = "".join(
        f"<li>{e(t['text'][lang])} <small>({', '.join(ev['timestamp'] for ev in t['evidence'] if ev.get('timestamp'))})</small></li>"
        for t in report["tips"])
    warns = "".join(f"<li>{e(w['text'][lang])}</li>" for w in report["warnings"])
    iv = report.get("interview") or {}
    dec = notes.get("decision")
    dec_txt = DECISION_NAMES[dec][1 if rtl else 0] if dec in DECISION_NAMES else L("not set", "لم يُحدَّد")
    return f"""<!doctype html><html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8">
<title>InterviewLens report</title><style>
body{{font-family:system-ui,Segoe UI,Tahoma,sans-serif;max-width:980px;margin:2rem auto;padding:0 1rem;color:#0f172a}}
h1{{color:#0b2a5b}}h2{{color:#0e7490;border-bottom:2px solid #22d3ee;padding-bottom:.2rem}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #cbd5e1;padding:.4rem;text-align:start}}
th{{background:#0b2a5b;color:#fff}}.card{{border-inline-start:4px solid #06b6d4;background:#f0f9ff;padding:.6rem 1rem;margin:.6rem 0}}
.note{{background:#fefce8;border:1px dashed #ca8a04;padding:.4rem .6rem}}
footer{{margin-top:2rem;font-size:.85rem;color:#475569;border-top:1px solid #cbd5e1;padding-top:.6rem}}</style></head><body>
<h1>InterviewLens — {L('Interview review', 'مراجعة المقابلة')}</h1>
<p>{L('Job', 'الوظيفة')}: <b>{e(iv.get('job_title') or '–')}</b> · {L('Candidate', 'المرشح')}: <b>{e(iv.get('candidate_label') or '–')}</b>
 · {L('Duration', 'المدة')}: {mmss(report['duration_s'])}</p>
<p>{L("Evaluator's decision (set by a human)", 'قرار المقيّم (يحدده إنسان)')}: <b>{e(dec_txt)}</b></p>
{f'<ul>{warns}</ul>' if warns else ''}
<h2>{L('Per-question overview', 'نظرة عامة لكل سؤال')}</h2>
<table><tr><th>{L('Time', 'الوقت')}</th><th>{L('Question', 'السؤال')}</th><th>{L('Answered?', 'هل أُجيب؟')}</th>
<th>{L('Points covered', 'النقاط المغطاة')}</th><th>{L('Silence before reply', 'الصمت قبل الرد')}</th>
<th>{L('Speech rate (wpm)', 'معدل الكلام')}</th><th>{L('Answer pattern', 'نمط الإجابة')}</th></tr>
{''.join(rows)}</table>
<h2>{L('Questions', 'الأسئلة')}</h2>{''.join(cards)}
<h2>{L('Change across the interview', 'التغيّر على مدار المقابلة')}</h2><ul>{trends}</ul>
<h2>{L('Suggested follow-ups', 'أسئلة متابعة مقترحة')}</h2><ul>{fus}</ul>
{f"<h2>{L('General notes', 'ملاحظات عامة')}</h2><p class='note'>{e(notes.get('general') or '')}</p>" if notes.get('general') else ''}
<footer>{e(report['disclaimer'][lang])}</footer></body></html>"""


def _card_html(q: dict, report: dict, lang: str, per_q_notes: dict, S) -> str:
    e = html.escape
    c = q.get("content") or {}
    pts = "".join(
        f"<li>{e(p['point'])} — <b>{S(p['status'])}</b>"
        f"{' (' + mmss(p['time_s']) + ') “' + e(p.get('quote') or '') + '”' if p.get('time_s') is not None else ''}</li>"
        for p in c.get("points", []))
    obs = next((o for o in report["observations"] if o["question_index"] == q["index"]), None)
    note = per_q_notes.get(q.get("question_id") or f"seg-{q['index']}")
    m = q.get("match") or {}
    rtl = lang == "ar"
    review = ""
    if m.get("status") == "needs_review":
        pct = f" ({round(m['confidence'] * 100)}%)" if m.get("confidence") is not None else ""
        review = f" · <b style='color:#b45309'>⚠ {'بحاجة إلى مراجعة' if rtl else 'needs review'}{pct}</b>"
    return (f"<div class='card'><b>{mmss(q['q_start'])} — {e(q.get('question_title') or q['question_text'])}</b>"
            f" · {S(q.get('match_status', ''))}{review}"
            f"{'<p>' + e(c.get('summary')) + '</p>' if c.get('summary') else ''}"
            f"{'<ul>' + pts + '</ul>' if pts else ''}"
            f"{'<p>' + e(obs['text'][lang]) + '</p>' if obs else ''}"
            f"{'<p class=note>' + e(note) + '</p>' if note else ''}</div>")

"""Report assembly + deterministic, evidence-based observation templates (Arabic / English).

Observation, trend and tip texts are generated from templates (no LLM) so every
sentence is traceable to measured numbers compared with the candidate's own baseline.
Wording describes observable patterns only — never honesty, emotion, confidence,
personality or suitability.
"""
from __future__ import annotations

import html
import time

from .change_detection import METRIC_SPECS, ORG_SCORE, analyze, spec
from .text_utils import mmss

REPORT_VERSION = 1

DISCLAIMER = {
    "en": "InterviewLens describes observable patterns to help you review your interview. It does not judge honesty, personality or suitability.",
    "ar": "يصف InterviewLens أنماطًا ملحوظة لمساعدتك على مراجعة مقابلتك. ولا يحكم على الصدق أو الشخصية أو الملاءمة للوظيفة.",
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
    "gaze_away_ratio": ("Head turned away (share)", "نسبة الالتفات بعيدًا"),
    "repetitive_movement_per_min": ("Repeated movement peaks per minute", "قمم الحركة المتكررة في الدقيقة"),
    "organization_score": ("Answer organization (0–2)", "تنظيم الإجابة (0–2)"),
}
QTYPE_NAMES = {"personal": ("personal", "الشخصية"), "technical": ("technical", "التقنية"),
               "behavioral": ("behavioral", "السلوكية"), "other": ("other", "الأخرى")}


def fmt(metric: str, v: float | None) -> str:
    if v is None:
        return "–"
    if metric == "gaze_away_ratio":
        return f"{v * 100:.0f}%"
    if metric in ("speech_rate_wpm", "answer_duration_s"):
        return f"{v:.0f}"
    if metric == "head_movement":
        return f"{v:.2f}"
    return f"{v:.1f}"


# (metric, direction) -> (en, ar). {v} value, {b} baseline (pre-formatted).
TEMPLATES: dict[tuple[str, str], tuple[str, str]] = {
    ("silence_before_s", "higher"): ("Silence before answering was longer ({v} s vs. your typical {b} s).",
                                     "كان الصمت قبل الإجابة أطول ({v} ث مقارنةً بمعدلك المعتاد {b} ث)."),
    ("silence_before_s", "lower"): ("You started answering sooner than usual ({v} s vs. {b} s).",
                                    "بدأت الإجابة أسرع من المعتاد ({v} ث مقابل {b} ث)."),
    ("speech_rate_wpm", "higher"): ("Speech was faster than your usual pace ({v} vs. {b} words/min).",
                                    "كان الكلام أسرع من معدلك المعتاد ({v} مقابل {b} كلمة/دقيقة)."),
    ("speech_rate_wpm", "lower"): ("Speech was slower than your usual pace ({v} vs. {b} words/min).",
                                   "كان الكلام أبطأ من معدلك المعتاد ({v} مقابل {b} كلمة/دقيقة)."),
    ("fillers_per_100_words", "higher"): ("Filler words were more frequent ({v} vs. {b} per 100 words).",
                                          "كانت كلمات الحشو أكثر تكرارًا ({v} مقابل {b} لكل 100 كلمة)."),
    ("fillers_per_100_words", "lower"): ("Filler words were less frequent than usual ({v} vs. {b} per 100 words).",
                                         "كانت كلمات الحشو أقل من المعتاد ({v} مقابل {b} لكل 100 كلمة)."),
    ("pauses_per_min", "higher"): ("There were more pauses inside the answer ({v} vs. {b} per minute).",
                                   "كانت التوقفات داخل الإجابة أكثر ({v} مقابل {b} في الدقيقة)."),
    ("pauses_per_min", "lower"): ("There were fewer pauses inside the answer ({v} vs. {b} per minute).",
                                  "كانت التوقفات داخل الإجابة أقل ({v} مقابل {b} في الدقيقة)."),
    ("answer_duration_s", "higher"): ("This answer was longer than your others ({v} s vs. {b} s).",
                                      "كانت هذه الإجابة أطول من إجاباتك الأخرى ({v} ث مقابل {b} ث)."),
    ("answer_duration_s", "lower"): ("This answer was shorter than your others ({v} s vs. {b} s).",
                                     "كانت هذه الإجابة أقصر من إجاباتك الأخرى ({v} ث مقابل {b} ث)."),
    ("loudness_mean_db", "higher"): ("Voice level was louder than in your other answers ({v} vs. {b} dB).",
                                     "كان مستوى الصوت أعلى من إجاباتك الأخرى ({v} مقابل {b} ديسيبل)."),
    ("loudness_mean_db", "lower"): ("Voice level was quieter than in your other answers ({v} vs. {b} dB).",
                                    "كان مستوى الصوت أخفض من إجاباتك الأخرى ({v} مقابل {b} ديسيبل)."),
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
    ("gaze_away_ratio", "higher"): ("Your head was turned away from your usual direction more often ({v} vs. {b} of the time).",
                                    "كان رأسك ملتفتًا بعيدًا عن اتجاهك المعتاد أكثر ({v} مقابل {b} من الوقت)."),
    ("gaze_away_ratio", "lower"): ("Your head was turned away less often than usual ({v} vs. {b} of the time).",
                                   "كان الالتفات بعيدًا أقل من المعتاد ({v} مقابل {b} من الوقت)."),
    ("repetitive_movement_per_min", "higher"): ("More repeated movement peaks (head/hands) were observed ({v} vs. {b} per minute).",
                                                "لوحظت قمم حركة متكررة أكثر (الرأس/اليدين) ({v} مقابل {b} في الدقيقة)."),
    ("repetitive_movement_per_min", "lower"): ("Fewer repeated movement peaks were observed ({v} vs. {b} per minute).",
                                               "لوحظت قمم حركة متكررة أقل ({v} مقابل {b} في الدقيقة)."),
}
CONTENT_TEMPLATES = {
    "answered_no": ("The answer did not appear to address the question directly.", "لم تبدُ الإجابة متعلقة بالسؤال بشكل مباشر."),
    "answered_partial": ("The answer addressed the question only partially.", "أجابت الإجابة عن السؤال بشكل جزئي."),
    "off_topic": ("Part of the answer moved away from the question's topic.", "ابتعد جزء من الإجابة عن موضوع السؤال."),
    "no_example": ("Your answer did not include a specific example of a real situation.", "لم تتضمن إجابتك مثالًا محددًا من موقف حقيقي."),
    "too_short": ("The answer was quite short ({wc} words).", "كانت الإجابة قصيرة جدًا ({wc} كلمة)."),
    "too_long": ("The answer was long ({dur} s); a shorter structure may be easier to follow.", "كانت الإجابة طويلة ({dur} ث)؛ قد يكون الهيكل الأقصر أسهل للمتابعة."),
    "fragmented": ("The answer structure was fragmented (restarts, pauses or fillers broke the flow).", "كان هيكل الإجابة متقطعًا (إعادة بدء أو توقفات أو كلمات حشو قطعت التسلسل)."),
}
COMPARE_SUFFIX = ("Compared with your other answers.", "مقارنةً بإجاباتك الأخرى.")

TIP_TEMPLATES = {
    ("silence_before_s", "higher"): ("Prepare a short opening line for questions like \"{q}\" (e.g. \"In my experience…\") so you can start while organizing your thoughts.",
                                     "جهّز جملة افتتاحية قصيرة لأسئلة مثل \"{q}\" (مثل: \"من خلال تجربتي…\") لتبدأ بينما ترتّب أفكارك."),
    ("speech_rate_wpm", "higher"): ("Slow down slightly in answers like \"{q}\": finish each idea, then take a short breath.",
                                    "خفّف السرعة قليلًا في إجابات مثل \"{q}\": أكمل كل فكرة ثم خذ نفسًا قصيرًا."),
    ("speech_rate_wpm", "lower"): ("Rehearse answers like \"{q}\" aloud a few times so the key points come more fluently.",
                                   "تدرّب على إجابات مثل \"{q}\" بصوت عالٍ عدة مرات لتأتي النقاط الأساسية بسلاسة أكبر."),
    ("fillers_per_100_words", "higher"): ("Replace filler words with a brief silent pause — they rose in \"{q}\".",
                                          "استبدل كلمات الحشو بتوقف قصير صامت — فقد زادت في \"{q}\"."),
    ("pauses_per_min", "higher"): ("Outline 2–3 key points before answering questions like \"{q}\" to reduce mid-answer pauses.",
                                   "حدّد 2–3 نقاط رئيسية قبل الإجابة عن أسئلة مثل \"{q}\" لتقليل التوقفات أثناء الإجابة."),
    ("gaze_away_ratio", "higher"): ("Place the camera at eye level and return your view to it after each point (see \"{q}\").",
                                    "ضع الكاميرا بمستوى العين وأعد نظرك إليها بعد كل نقطة (انظر \"{q}\")."),
    ("head_movement", "higher"): ("Review the moments where head movement increased (\"{q}\"); a stable framing makes video answers easier to follow.",
                                  "راجع اللحظات التي زادت فيها حركة الرأس (\"{q}\")؛ الإطار الثابت يجعل متابعة الإجابة أسهل."),
    ("repetitive_movement_per_min", "higher"): ("Watch \"{q}\" again: repeated hand/head movements were more frequent there; try resting your hands between gestures.",
                                                "شاهد \"{q}\" مرة أخرى: كانت الحركات المتكررة أكثر هناك؛ جرّب إراحة يديك بين الإيماءات."),
    ("posture_shift_per_min", "higher"): ("Settle into a comfortable, stable seated position before recording (posture shifts rose in \"{q}\").",
                                          "اتخذ وضعية جلوس مريحة وثابتة قبل التسجيل (زادت تغيّرات الجلسة في \"{q}\")."),
    ("answer_duration_s", "higher"): ("Lead with your main point in long answers like \"{q}\" and aim for about 1–2 minutes.",
                                      "ابدأ بالفكرة الرئيسية في الإجابات الطويلة مثل \"{q}\" واستهدف دقيقة إلى دقيقتين تقريبًا."),
    "no_example": ("Use the STAR method (Situation, Task, Action, Result) to add one concrete example to answers like \"{q}\".",
                   "استخدم طريقة STAR (الموقف، المهمة، الإجراء، النتيجة) لإضافة مثال واقعي لإجابات مثل \"{q}\"."),
    "fragmented": ("Structure answers as point → example → result; \"{q}\" was less organized than others.",
                   "رتّب إجاباتك: الفكرة ← المثال ← النتيجة؛ كانت \"{q}\" أقل تنظيمًا من غيرها."),
    "too_short": ("Expand short answers like \"{q}\" with one supporting detail or example.",
                  "وسّع الإجابات القصيرة مثل \"{q}\" بتفصيل داعم أو مثال واحد."),
    "answered": ("Start by restating the key word of the question (\"{q}\") to keep your answer on target.",
                 "ابدأ بإعادة الكلمة المفتاحية في السؤال (\"{q}\") لتبقى إجابتك مركّزة."),
    "progression": ("Your {m} changed steadily toward the end of the interview; practise full-length mock sessions so later answers keep the same rhythm.",
                    "تغيّر {m} تدريجيًا نحو نهاية المقابلة؛ تدرّب على جلسات محاكاة كاملة لتحافظ الإجابات الأخيرة على الإيقاع نفسه."),
}

WARNINGS = {
    "audio_only": ("Audio-only recording: body-language indicators are not available.", "تسجيل صوتي فقط: مؤشرات لغة الجسد غير متاحة."),
    "short_recording": ("Very short recording: analysis accuracy may be lower.", "تسجيل قصير جدًا: قد تكون دقة التحليل أقل."),
    "poor_audio": ("Speech recognition confidence is low (poor audio?): analysis accuracy may be lower.", "ثقة التعرف على الكلام منخفضة (جودة صوت ضعيفة؟): قد تكون دقة التحليل أقل."),
    "no_questions": ("No questions were detected. Use \"Edit segments\" to mark questions and answers manually.", "لم يتم اكتشاف أسئلة. استخدم \"تعديل المقاطع\" لتحديد الأسئلة والإجابات يدويًا."),
    "few_answers": ("Fewer than 3 answers: comparison with your own baseline is limited.", "أقل من 3 إجابات: المقارنة مع معدلك الشخصي محدودة."),
    "offline_mode": ("Offline analysis mode (no Gemini key): question detection and content labels use simpler heuristics.", "وضع التحليل دون اتصال (بدون مفتاح Gemini): اكتشاف الأسئلة وتصنيف المحتوى يعتمد على قواعد أبسط."),
    "no_video_detected": ("No person could be tracked in the video: body-language indicators are not available.", "تعذّر تتبّع الشخص في الفيديو: مؤشرات لغة الجسد غير متاحة."),
}

EXAMPLE_HINTS = ["example", "time when", "situation", "tell me about a time", "describe a time", "مثال", "موقف", "مره", "تجربه"]


def _bi(pair: tuple[str, str], **kw) -> dict:
    return {"en": pair[0].format(**kw), "ar": pair[1].format(**kw)}


def _needs_example(question: str, qtype: str) -> bool:
    ql = question.lower()
    return qtype == "behavioral" or any(h in ql for h in EXAMPLE_HINTS)


def content_issues(q: dict) -> list[str]:
    c = q.get("content") or {}
    issues = []
    if c.get("answered") == "no":
        issues.append("answered_no")
    elif c.get("answered") == "partial":
        issues.append("answered_partial")
    if c.get("off_topic"):
        issues.append("off_topic")
    if c.get("has_example") is False and _needs_example(q.get("question_text", ""), c.get("question_type", "other")):
        issues.append("no_example")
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


def build_observations(questions: list[dict], baseline: dict) -> list[dict]:
    obs = []
    for q in questions:
        flags = q.get("flags", {})
        issues = content_issues(q)
        if not flags and not issues:
            continue
        evidence, sentences_en, sentences_ar = [], [], []
        # Speech/timing first, then voice, then movement (same order as METRIC_SPECS); ties by |z|.
        order = list(METRIC_SPECS)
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
            txt = _bi(CONTENT_TEMPLATES[issue], wc=q["metrics"].get("word_count", 0),
                      dur=f"{q['metrics'].get('answer_duration_s', 0):.0f}")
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
            "question_title": q.get("question_title") or q.get("question_text", ""),
            "timestamp_s": round(ts, 2),
            "timestamp": mmss(ts),
            "severity": severity,
            "evidence": evidence,
            "content_flags": issues,
            "text": {"en": " ".join(sentences_en), "ar": " ".join(sentences_ar)},
        })
    return obs


def _short(q: dict, n: int = 60) -> str:
    t = q.get("question_title") or q.get("question_text", "")
    return t if len(t) <= n else t[: n - 1] + "…"


def build_tips(questions: list[dict], baseline: dict, trends: dict) -> list[dict]:
    tips: dict[str, dict] = {}

    def add(key, tpl, q, ev):
        if key not in tips:
            tips[key] = {"id": f"tip-{len(tips)}", "key": key, "text": _bi(tpl, q=_short(q)), "evidence": []}
        tips[key]["evidence"].append(ev)

    for q in questions:
        ts = _observation_time(q)
        for metric, direction in (q.get("flags") or {}).items():
            tpl = TIP_TEMPLATES.get((metric, direction))
            if tpl:
                add(f"{metric}:{direction}", tpl, q, {"question_index": q["index"], "timestamp_s": round(ts, 2),
                                                     "timestamp": mmss(ts), "metric": metric,
                                                     "value": q["metrics"].get(metric), "baseline": baseline.get(metric)})
        for issue in content_issues(q):
            key = "answered" if issue in ("answered_no", "answered_partial", "off_topic") else issue
            if key in TIP_TEMPLATES:
                t0 = q["metrics"].get("answer_onset_s") or q["a_start"]
                add(key, TIP_TEMPLATES[key], q, {"question_index": q["index"], "timestamp_s": round(t0, 2),
                                                "timestamp": mmss(t0), "metric": issue, "value": None, "baseline": None})
    for p in trends.get("progression", []):
        if p["metric"] in ("silence_before_s", "fillers_per_100_words", "pauses_per_min") and p["direction"] == "increase":
            names = METRIC_NAMES[p["metric"]]
            key = f"progression:{p['metric']}"
            tips[key] = {"id": f"tip-{len(tips)}", "key": key,
                         "text": {"en": TIP_TEMPLATES["progression"][0].format(m=names[0].lower()),
                                  "ar": TIP_TEMPLATES["progression"][1].format(m=names[1])},
                         "evidence": [{"question_index": None, "timestamp_s": None, "timestamp": None, "metric": p["metric"],
                                       "value": p["last"], "baseline": p["first"]}]}
    return list(tips.values())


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


def build_report(*, job_id: str, media: dict, transcript: dict, segments: list[dict], metrics: list[dict],
                 content: list[dict], source: str, z_threshold: float = 1.5, video_tracked: bool = True,
                 llm_configured: bool = False) -> dict:
    questions = []
    for seg, m, c in zip(segments, metrics, content):
        q = dict(seg)
        q["metrics"] = m
        q["content"] = c
        questions.append(q)
    cd = analyze(questions, z_threshold)
    for q, pq in zip(questions, cd["per_question"]):
        q["z"], q["flags"], q["indicators"] = pq["z"], pq["flags"], pq["indicators"]
        q["labels"] = table_labels(q)
        q["organization_score"] = ORG_SCORE.get((q["content"] or {}).get("organization", ""))
    baseline = cd["baseline"]
    observations = build_observations(questions, baseline)
    tips = build_tips(questions, baseline, cd["trends"])

    warnings = []
    duration = media.get("duration_s", 0)
    if not media.get("has_video"):
        warnings.append("audio_only")
    elif not video_tracked:
        warnings.append("no_video_detected")
    if duration < 60:
        warnings.append("short_recording")
    mp = transcript.get("mean_word_probability")
    if not transcript.get("words") or (mp is not None and mp < 0.6):
        warnings.append("poor_audio")
    if not segments:
        warnings.append("no_questions")
    elif len(segments) < 3:
        warnings.append("few_answers")
    if source == "heuristic" and not llm_configured:
        warnings.append("offline_mode")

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
        "warnings": [{"code": w, "text": _bi(WARNINGS[w])} for w in warnings],
        "metric_specs": {k: {**spec(k), "name": {"en": v[0], "ar": v[1]}} for k, v in METRIC_NAMES.items()},
        "baseline": baseline,
        "questions": questions,
        "observations": observations,
        "trends": {**cd["trends"], "statements": trend_statements(cd["trends"])},
        "tips": tips,
        "transcript": {"language": transcript.get("language"),
                       "words": [{"w": w["w"], "s": w["s"], "e": w["e"]} for w in transcript.get("words", [])]},
    }


# ---------------------------------------------------------------- HTML export

def render_html(report: dict, lang: str = "en") -> str:
    lang = "ar" if lang == "ar" else "en"
    rtl = lang == "ar"
    L = (lambda en, ar: ar if rtl else en)
    e = html.escape
    rows = []
    for q in report["questions"]:
        m = q["metrics"]
        lab = q.get("labels", {})
        rows.append(
            f"<tr><td>{mmss(q['q_start'])}</td><td>{e(q.get('question_title') or q['question_text'])}</td>"
            f"<td>{fmt('speech_rate_wpm', m.get('speech_rate_wpm'))} ({e(lab.get('speech_rate', ''))})</td>"
            f"<td>{fmt('silence_before_s', m.get('silence_before_s'))} s</td>"
            f"<td>{fmt('fillers_per_100_words', m.get('fillers_per_100_words'))}</td>"
            f"<td>{e(lab.get('answer_pattern', '').replace('_', ' '))}</td></tr>")
    obs = "".join(
        f"<div class='card'><b>{o['timestamp']} — {e(o['question_title'])}</b><p>{e(o['text'][lang])}</p></div>"
        for o in report["observations"]) or f"<p>{L('No notable deviations.', 'لا توجد انحرافات ملحوظة.')}</p>"
    trends = "".join(f"<li>{e(s['text'][lang])}</li>" for s in report["trends"]["statements"])
    tips = "".join(
        f"<li>{e(t['text'][lang])} <small>({', '.join(ev['timestamp'] for ev in t['evidence'] if ev.get('timestamp'))})</small></li>"
        for t in report["tips"])
    warns = "".join(f"<li>{e(w['text'][lang])}</li>" for w in report["warnings"])
    return f"""<!doctype html><html lang="{lang}" dir="{'rtl' if rtl else 'ltr'}"><head><meta charset="utf-8">
<title>InterviewLens report</title><style>
body{{font-family:system-ui,Segoe UI,Tahoma,sans-serif;max-width:960px;margin:2rem auto;padding:0 1rem;color:#0f172a}}
h1{{color:#0b2a5b}}h2{{color:#0e7490;border-bottom:2px solid #22d3ee;padding-bottom:.2rem}}
table{{border-collapse:collapse;width:100%}}td,th{{border:1px solid #cbd5e1;padding:.4rem;text-align:start}}
th{{background:#0b2a5b;color:#fff}}.card{{border-inline-start:4px solid #06b6d4;background:#f0f9ff;padding:.6rem 1rem;margin:.6rem 0}}
footer{{margin-top:2rem;font-size:.85rem;color:#475569;border-top:1px solid #cbd5e1;padding-top:.6rem}}</style></head><body>
<h1>InterviewLens — {L('Interview review report', 'تقرير مراجعة المقابلة')}</h1>
<p>{L('Duration', 'المدة')}: {mmss(report['duration_s'])} · {L('Questions', 'الأسئلة')}: {len(report['questions'])}</p>
{f'<ul>{warns}</ul>' if warns else ''}
<h2>{L('Per-question overview', 'نظرة عامة لكل سؤال')}</h2>
<table><tr><th>{L('Time', 'الوقت')}</th><th>{L('Question', 'السؤال')}</th><th>{L('Speech rate (wpm)', 'معدل الكلام')}</th>
<th>{L('Silence before reply', 'الصمت قبل الرد')}</th><th>{L('Fillers /100 words', 'الحشو/100 كلمة')}</th><th>{L('Answer pattern', 'نمط الإجابة')}</th></tr>
{''.join(rows)}</table>
<h2>{L('Observations', 'الملاحظات')}</h2>{obs}
<h2>{L('Change across the interview', 'التغيّر على مدار المقابلة')}</h2><ul>{trends}</ul>
<h2>{L('Improvement tips', 'نصائح للتحسين')}</h2><ul>{tips}</ul>
<footer>{e(report['disclaimer'][lang])}</footer></body></html>"""

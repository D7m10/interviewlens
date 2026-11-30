"""Generate the clearly-fictional synthetic sample report used by the demo button
before any real interview has been processed.

    python scripts/make_sample_report.py      (writes backend/demo_data/sample_report.json)

The transcript, timings and metrics are invented ("Sample Candidate") and exist
only so the UI can be shown end to end without a video.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.pipeline.report import build_report  # noqa: E402
from app.storage import write_json  # noqa: E402

random.seed(7)

# question, answer, wpm, silence_before, pauses, content flags, video metrics
SCRIPT = [
    ("Thanks for joining us today. Could you introduce yourself?",
     "Sure. My name is Sample Candidate and I am a final year software engineering student. "
     "I enjoy building web applications, and during my internship I worked on a booking system used by three clinics. "
     "Outside of class I organize a small coding club where we practice algorithms every week.",
     138, 1.2, 1, dict(answered="yes", off_topic=False, has_example=True, length_label="ok", organization="organized",
                       question_type="personal"), (0.42, 0.6, 0.08, 4.0)),
    ("Great. Tell me about a project you are proud of.",
     "So the project I am most proud of is a study planner app. I built the backend with FastAPI and the frontend with React, "
     "and we used a recommendation module that suggests study slots based on deadlines. We had around two hundred students "
     "testing it, and I handled the database design, the API, the deployment on a small cloud server, and the analytics dashboard, "
     "and we improved the response time from two seconds to about three hundred milliseconds by adding caching and indexes.",
     171, 0.4, 1, dict(answered="yes", off_topic=False, has_example=True, length_label="ok", organization="organized",
                       question_type="technical"), (0.55, 0.9, 0.1, 6.0)),
    ("What is your biggest weakness?",
     "Umm, I think, uh, my weakness is, you know, sometimes I, um, I spend too much time on, uh, small details. "
     "Like, I want things to be, um, perfect, and so, uh, sometimes it takes longer.",
     112, 3.8, 4, dict(answered="partial", off_topic=False, has_example=False, length_label="too_short",
                       organization="fragmented", question_type="personal"), (1.05, 2.4, 0.34, 12.0)),
    ("How do you handle work pressure?",
     "I make a list of tasks and prioritize the urgent ones. Then I focus on one task at a time.",
     158, 0.6, 0, dict(answered="yes", off_topic=False, has_example=False, length_label="too_short", organization="somewhat",
                       question_type="behavioral"), (0.5, 0.8, 0.12, 5.0)),
    ("Tell me about a time you dealt with failure.",
     "Uh, well, um, failure is, you know, part of learning. I think everyone fails sometimes and, um, "
     "the important thing is to, uh, keep going and learn and improve yourself over time.",
     124, 2.9, 3, dict(answered="partial", off_topic=False, has_example=False, length_label="ok", organization="fragmented",
                       question_type="behavioral"), (0.95, 2.0, 0.3, 10.0)),
    ("Why do you want to join our team?",
     "I like that your team builds products for education, which matches my study planner project. "
     "For example, your tutoring platform solves a problem I saw at university, and I would like to learn from experienced engineers.",
     145, 1.0, 1, dict(answered="yes", off_topic=False, has_example=True, length_label="ok", organization="organized",
                       question_type="personal"), (0.48, 0.7, 0.1, 5.0)),
]
FILLERS = {"umm", "um", "uh", "like,", "you", "know,", "well,"}


def main() -> None:
    words, segments, metrics, content = [], [], [], []
    t = 2.0
    for i, (q, a, wpm, sil, n_pauses, flags, video) in enumerate(SCRIPT):
        q_start = t
        for tok in q.split():
            words.append({"w": tok, "s": round(t, 2), "e": round(t + 0.33, 2), "p": 0.95})
            t += 0.38
        q_end = words[-1]["e"]
        t = q_end + sil
        a_start = t
        toks = a.split()
        per_word = 60.0 / wpm
        pause_at = set(random.sample(range(3, len(toks) - 2), n_pauses)) if n_pauses else set()
        pause_total, filler_times = 0.0, []
        for k, tok in enumerate(toks):
            if k in pause_at:
                t += 1.4
                pause_total += 1.4
            words.append({"w": tok, "s": round(t, 2), "e": round(t + per_word * 0.85, 2), "p": 0.93})
            if tok.lower().strip(",.") in {"umm", "um", "uh"} or tok.lower() in ("like,",):
                filler_times.append(round(t, 2))
            t += per_word
        a_end = words[-1]["e"]
        n_fill = sum(1 for tok in toks if tok.lower().strip(",.") in {"umm", "um", "uh"}) + \
            a.lower().count("you know") + a.lower().count("like,")
        duration = a_end - a_start
        hm, posture, gaze, rep = video
        segments.append({"index": i, "question_text": q, "question_title": q, "q_start": round(q_start, 2),
                         "q_end": q_end, "a_start": round(a_start, 2), "a_end": a_end})
        metrics.append({
            "word_count": len(toks), "silence_before_s": sil, "answer_duration_s": round(duration, 1),
            "pause_count": n_pauses, "pause_total_s": round(pause_total, 1),
            "pauses_per_min": round(n_pauses / (duration / 60), 2),
            "longest_pause": None,
            "speech_rate_wpm": float(wpm), "filler_count": n_fill,
            "fillers_per_100_words": round(100 * n_fill / len(toks), 2), "filler_times": filler_times,
            "loudness_mean_db": round(-22 + random.uniform(-1, 1), 1),
            "loudness_var": round(5 + random.uniform(-0.5, 0.5), 1),
            "pitch_var": round(2.4 + random.uniform(-0.3, 0.3), 1),
            "head_movement": hm, "posture_shift_events": int(round(posture * duration / 60)),
            "posture_shift_per_min": posture, "gaze_away_ratio": gaze,
            "repetitive_movement_count": int(round(rep * duration / 60)), "repetitive_movement_per_min": rep,
            "answer_onset_s": round(a_start, 2), "mean_word_prob": 0.93,
        })
        content.append({**flags, "evidence_quote": " ".join(toks[:14]) + " …"})
        t = a_end + 2.5
    duration = round(t + 2, 1)
    transcript = {"language": "en", "mean_word_probability": 0.93, "words": words}
    rep = build_report(job_id="sample", media={"duration_s": duration, "has_video": True}, transcript=transcript,
                       segments=segments, metrics=metrics, content=content, source="sample", llm_configured=True)
    rep["is_sample"] = True
    rep["filename"] = "Fictional sample interview (synthetic data)"
    rep["media_url"] = None
    out = ROOT / "backend" / "demo_data" / "sample_report.json"
    write_json(out, rep)
    print(f"wrote {out} ({len(rep['questions'])} questions, {len(rep['observations'])} observations)")


if __name__ == "__main__":
    main()

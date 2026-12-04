"""Generate the clearly-fictional synthetic sample report used by the demo button
before any real interview has been processed.

    python scripts/make_sample_report.py      (writes backend/demo_data/sample_report.json)

Company scenario: job "Customer Service Specialist", 5 questions entered by the company
with expected points, one fictional candidate ("Candidate A — fictional"). The answer to
"Tell us about a time you dealt with an angry customer" misses the expected points (no
specific example) and shows a longer silence and more fillers. The transcript, timings
and metrics are invented and exist only so the UI can be shown without a video.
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

QUESTIONS = [
    {"id": "q1", "text": "Can you introduce yourself and your customer service experience?", "type": "personal",
     "expected_points": ["Mentions relevant customer-facing experience", "Mentions communication or support skills"]},
    {"id": "q2", "text": "Tell us about a time you dealt with an angry customer.", "type": "behavioral",
     "expected_points": ["Describes a specific situation", "Explains what they did", "States the result"]},
    {"id": "q3", "text": "How do you prioritize when many customers are waiting?", "type": "behavioral",
     "expected_points": ["Explains a prioritization method", "Mentions keeping customers informed"]},
    {"id": "q4", "text": "Which tools or systems have you used for customer support?", "type": "technical",
     "expected_points": ["Names specific tools (CRM, ticketing)", "Describes how they used them"]},
    {"id": "q5", "text": "Why do you want to work in customer service with us?", "type": "personal",
     "expected_points": ["Connects motivation to the role", "Mentions something specific about the company"]},
]
INTERVIEW = {"id": "sample", "job_title": "Customer Service Specialist", "language": "en",
             "candidate_label": "Candidate A (fictional)", "criteria": "Clear communication, ownership of customer issues.",
             "questions": [{**q, "order": i} for i, q in enumerate(QUESTIONS)], "created_at": 1767225600}

# (question id or None for an additional question, spoken question, answer sentences, wpm, silence, pauses,
#  content (answered, has_example, length, organization, summary), points [(status, sentence index)], video)
SCRIPT = [
    ("q1", "Thanks for coming in. Can you introduce yourself and tell us about your customer service experience?",
     ["Sure. I worked for two years at a telecom call center handling billing questions.",
      "Before that I worked part time at a bookstore helping customers find orders.",
      "I enjoy explaining things clearly and following up until the issue is closed."],
     140, 1.1, 1, ("yes", True, "ok", "organized",
                   "The candidate described two years at a telecom call center handling billing questions and earlier bookstore work, and said they like explaining clearly and following up."),
     [("covered", 0), ("covered", 2)], (0.42, 0.6, 4.0)),
    ("q2", "Tell us about a time you dealt with an angry customer.",
     ["Umm, I think, uh, angry customers are, you know, normal in this job.",
      "Uh, I always try to be, um, calm and nice to them, and, uh, listen.",
      "Like, it is, um, important to stay professional."],
     114, 4.1, 3, ("partial", False, "too_short", "fragmented",
                   "The candidate spoke in general terms about staying calm and professional with angry customers, without describing a specific case."),
     [("not_covered", None), ("partial", 1), ("not_covered", None)], (1.0, 2.2, 11.0)),
    ("q3", "How do you prioritize when many customers are waiting?",
     ["First I check which issues block the customer completely, like no service at all.",
      "Then I answer quick questions in between so the queue moves.",
      "I also tell waiting customers the expected time so they are informed."],
     150, 0.8, 1, ("yes", False, "ok", "organized",
                   "The candidate described handling blocking issues first, answering quick questions in between, and telling waiting customers the expected time."),
     [("covered", 0), ("covered", 2)], (0.5, 0.8, 5.0)),
    (None, "Are you comfortable working weekend shifts?",
     ["Yes, I can work two weekends a month."],
     145, 0.7, 0, ("yes", False, "too_short", "organized", "The candidate said they can work two weekends a month."),
     [], (0.45, 0.6, 4.0)),
    ("q4", "Which tools or systems have you used for customer support?",
     ["At the call center we used Zendesk for tickets and Salesforce as our CRM.",
      "I tagged every ticket by topic and used macros for common billing answers, which cut my reply time."],
     158, 0.9, 0, ("yes", True, "ok", "organized",
                   "The candidate named Zendesk and Salesforce and described tagging tickets and using macros for common answers."),
     [("covered", 0), ("covered", 1)], (0.5, 0.7, 5.0)),
    ("q5", "Why do you want to work in customer service with us?",
     ["I like solving problems for people and seeing the issue closed.",
      "I also read that your team answers in Arabic and English, and I speak both."],
     146, 1.0, 1, ("yes", False, "ok", "organized",
                   "The candidate said they like solving problems for people and mentioned the team's Arabic and English support."),
     [("covered", 0), ("covered", 1)], (0.48, 0.7, 5.0)),
]
FILLER_TOKENS = {"umm", "um", "uh"}
# Invented match certainty for the sample; q4 is shown as an uncertain match so the review flow can be demonstrated.
_OK = {"status": "confirmed", "source": "embedding", "out_of_order": False, "speaker_verified": False}
SAMPLE_MATCH = {
    "q1": {**_OK, "confidence": 0.86, "score": 0.92, "margin": 0.41},
    "q2": {**_OK, "confidence": 0.9, "score": 1.05, "margin": 0.52},
    "q3": {**_OK, "confidence": 0.81, "score": 0.88, "margin": 0.33},
    "q4": {**_OK, "status": "needs_review", "confidence": 0.47, "score": 0.69, "margin": 0.06},
    "q5": {**_OK, "confidence": 0.84, "score": 0.9, "margin": 0.38},
}


def main() -> None:
    words, segments, metrics, content = [], [], [], []
    t = 2.0
    qmap = {q["id"]: q for q in QUESTIONS}
    for i, (qid, spoken, answer, wpm, sil, n_pauses, c, points, video) in enumerate(SCRIPT):
        q_start = t
        for tok in spoken.split():
            words.append({"w": tok, "s": round(t, 2), "e": round(t + 0.33, 2), "p": 0.95})
            t += 0.38
        q_end = words[-1]["e"]
        t = q_end + sil
        a_start = t
        per_word = 60.0 / wpm
        all_toks = [tok for s in answer for tok in s.split()]
        pause_at = set(random.sample(range(3, max(4, len(all_toks) - 2)), n_pauses)) if n_pauses else set()
        k, sent_starts, filler_times, pause_total, n_fill = 0, [], [], 0.0, 0
        for s in answer:
            sent_starts.append(None)
            for tok in s.split():
                if k in pause_at:
                    t += 1.4
                    pause_total += 1.4
                if sent_starts[-1] is None:
                    sent_starts[-1] = round(t, 2)
                words.append({"w": tok, "s": round(t, 2), "e": round(t + per_word * 0.85, 2), "p": 0.93})
                if tok.lower().strip(",.") in FILLER_TOKENS:
                    filler_times.append(round(t, 2))
                    n_fill += 1
                t += per_word
                k += 1
            n_fill += s.lower().count("you know") + s.lower().count("like,")
        a_end = words[-1]["e"]
        duration = a_end - a_start
        hm, posture, rep = video
        q = qmap.get(qid) if qid else None
        segments.append({"index": i, "question_id": qid, "source": "entered" if q else "additional",
                         "question_text": q["text"] if q else spoken, "question_title": q["text"] if q else spoken,
                         "spoken_text": spoken, "q_start": round(q_start, 2), "q_end": q_end,
                         "a_start": round(a_start, 2), "a_end": a_end, "answer_detected": True,
                         "match": SAMPLE_MATCH.get(qid, {"status": "additional", "source": "question_like"})})
        metrics.append({
            "word_count": len(all_toks), "silence_before_s": sil, "answer_duration_s": round(duration, 1),
            "pause_count": n_pauses, "pause_total_s": round(pause_total, 1),
            "pauses_per_min": round(n_pauses / (duration / 60), 2), "longest_pause": None,
            "speech_rate_wpm": float(wpm), "filler_count": n_fill,
            "fillers_per_100_words": round(100 * n_fill / len(all_toks), 2), "filler_times": filler_times,
            "loudness_mean_db": round(-22 + random.uniform(-1, 1), 1),
            "loudness_var": round(5 + random.uniform(-0.5, 0.5), 1),
            "pitch_var": round(2.4 + random.uniform(-0.3, 0.3), 1),
            "head_movement": hm, "posture_shift_events": int(round(posture * duration / 60)),
            "posture_shift_per_min": posture,
            "repetitive_movement_count": int(round(rep * duration / 60)), "repetitive_movement_per_min": rep,
            "answer_onset_s": round(a_start, 2), "mean_word_prob": 0.93,
        })
        answered, has_ex, length, org, summary = c
        pts = []
        for (status, si), text in zip(points, (q or {}).get("expected_points", [])):
            pts.append({"point": text, "status": status, "quote": answer[si] if si is not None else "",
                        "time_s": sent_starts[si] if si is not None else None})
        content.append({"answered": answered, "off_topic": False, "has_example": has_ex, "length_label": length,
                        "organization": org, "question_type": (q or {}).get("type", "other"),
                        "summary": summary, "summary_source": "sample", "evidence_quote": answer[0], "points": pts})
        t = a_end + 2.5
    duration = round(t + 2, 1)
    transcript = {"language": "en", "mean_word_probability": 0.93, "words": words}
    rep = build_report(job_id="sample", media={"duration_s": duration, "has_video": True}, transcript=transcript,
                       segments=segments, metrics=metrics, content=content, source="sample", llm_configured=True,
                       interview=INTERVIEW)
    rep["is_sample"] = True
    rep["filename"] = "Fictional sample interview (synthetic data)"
    rep["media_url"] = None
    out = ROOT / "backend" / "demo_data" / "sample_report.json"
    write_json(out, rep)
    print(f"wrote {out} ({len(rep['questions'])} questions, {len(rep['observations'])} observations, "
          f"{len(rep['tips'])} follow-ups)")


if __name__ == "__main__":
    main()

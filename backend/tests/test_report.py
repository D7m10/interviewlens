import json
import re

from app.pipeline.report import build_report, render_html

FORBIDDEN = re.compile(r"\b(lie|lying|honest|dishonest|nervous|anxious|confiden\w*|stress\w*|emotion\w*|personality|hire|suitab\w*)\b", re.I)


def _fixture():
    qs = [("Introduce yourself", 0, 3, 140, 1.2, 2.0, "personal", True, "organized"),
          ("Talk about your project", 60, 63, 165, 0.4, 2.5, "technical", True, "organized"),
          ("What is your biggest weakness?", 140, 143, 112, 3.8, 9.5, "personal", False, "fragmented"),
          ("How do you handle work pressure?", 200, 203, 150, 0.6, 3.0, "behavioral", True, "somewhat"),
          ("Tell me about a time you failed", 260, 263, 138, 1.0, 2.2, "behavioral", False, "organized")]
    segments, metrics, content = [], [], []
    for i, (q, qs_, qe, rate, sil, fil, qtype, ex, org) in enumerate(qs):
        segments.append({"index": i, "question_text": q, "question_title": q, "q_start": qs_, "q_end": qe,
                         "a_start": qe + sil, "a_end": qe + 45})
        metrics.append({"speech_rate_wpm": rate, "silence_before_s": sil, "fillers_per_100_words": fil,
                        "pauses_per_min": 3.0, "answer_duration_s": 45, "word_count": 100,
                        "filler_times": [qe + sil + 5, qe + sil + 6, qe + sil + 7], "answer_onset_s": qe + sil,
                        "longest_pause": None})
        content.append({"answered": "yes", "off_topic": False, "has_example": ex, "length_label": "ok",
                        "organization": org, "question_type": qtype, "evidence_quote": "..."})
    transcript = {"language": "en", "mean_word_probability": 0.9, "words": [{"w": "hi", "s": 0, "e": 0.2}]}
    return build_report(job_id="x" * 32, media={"duration_s": 320, "has_video": False}, transcript=transcript,
                        segments=segments, metrics=metrics, content=content, source="heuristic")


def test_report_structure_and_observation():
    rep = _fixture()
    assert len(rep["questions"]) == 5
    assert rep["baseline"]["silence_before_s"] == 1.0
    weakness = next(o for o in rep["observations"] if o["question_index"] == 2)
    assert weakness["timestamp"] == "02:23"  # silence flagged → timestamp at end of question
    metrics = {e["metric"] for e in weakness["evidence"]}
    assert {"silence_before_s", "fillers_per_100_words"} <= metrics
    assert "3.8 s" in weakness["text"]["en"] and "1.0 s" in weakness["text"]["en"]
    assert "fragmented" in weakness["content_flags"]
    # behavioral question without a concrete example is mentioned
    failed = next(o for o in rep["observations"] if o["question_index"] == 4)
    assert "no_example" in failed["content_flags"]
    assert "مثالًا" in failed["text"]["ar"]
    assert rep["questions"][2]["labels"]["answer_pattern"] == "fragmented"
    assert rep["questions"][1]["labels"]["speech_rate"] == "faster"
    assert any(w["code"] == "audio_only" for w in rep["warnings"])
    assert rep["tips"] and all(t["evidence"] for t in rep["tips"])
    json.dumps(rep)  # serializable


def test_report_text_never_judges_person():
    rep = _fixture()
    texts = [o["text"]["en"] for o in rep["observations"]] + [t["text"]["en"] for t in rep["tips"]] + \
            [s["text"]["en"] for s in rep["trends"]["statements"]]
    for t in texts:
        assert not FORBIDDEN.search(t), t


def test_empty_report_has_no_questions_warning():
    rep = build_report(job_id="y" * 32, media={"duration_s": 30, "has_video": True}, transcript={"words": []},
                       segments=[], metrics=[], content=[], source="heuristic")
    codes = {w["code"] for w in rep["warnings"]}
    assert {"no_questions", "short_recording", "poor_audio"} <= codes
    assert rep["trends"]["statements"][0]["kind"] == "none"


def test_render_html_both_languages():
    rep = _fixture()
    en = render_html(rep, "en")
    ar = render_html(rep, "ar")
    assert "dir=\"rtl\"" in ar and "What is your biggest weakness?" in en
    assert "does not judge honesty" in en


def test_no_answer_needs_review_and_match_log():
    from app.pipeline.answer_analysis import no_answer_content

    iv = {"id": "x", "job_title": "Job", "questions": [
        {"id": "q1", "order": 0, "text": "Introduce yourself", "type": "personal", "expected_points": ["experience"]},
        {"id": "q2", "order": 1, "text": "Why this job?", "type": "personal", "expected_points": []},
        {"id": "q3", "order": 2, "text": "Never matched", "type": "other", "expected_points": []}]}
    segments = [
        {"index": 0, "question_id": "q1", "question_text": "Introduce yourself", "spoken_text": "Introduce yourself",
         "q_start": 0, "q_end": 2, "a_start": 2, "a_end": 2, "answer_detected": False,
         "match": {"status": "confirmed", "confidence": 0.9, "score": 0.9, "margin": 0.3, "source": "fuzzy"}},
        {"index": 1, "question_id": "q2", "question_text": "Why this job?", "spoken_text": "Why this job",
         "q_start": 3, "q_end": 5, "a_start": 6, "a_end": 30, "answer_detected": True,
         "match": {"status": "needs_review", "confidence": 0.4, "score": 0.6, "margin": 0.02, "source": "fuzzy"}}]
    metrics = [{"word_count": 0, "answer_onset_s": 2}, {"word_count": 40, "answer_onset_s": 6, "answer_duration_s": 24}]
    content = [no_answer_content(iv["questions"][0]),
               {"answered": "yes", "off_topic": False, "has_example": True, "length_label": "ok",
                "organization": "organized", "question_type": "personal", "points": []}]
    rep = build_report(job_id="x" * 32, media={"duration_s": 40, "has_video": False},
                       transcript={"language": "en", "words": [{"w": "hi", "s": 0, "e": 0.2}]},
                       segments=segments, metrics=metrics, content=content, source="heuristic", interview=iv)
    q1, q2 = rep["questions"]
    assert q1["match_status"] == "no_answer" and q2["needs_review"] and not q1["needs_review"]
    assert rep["needs_review_count"] == 1
    codes = {w["code"] for w in rep["warnings"]}
    assert {"no_answer", "needs_review", "not_detected"} <= codes
    obs = next(o for o in rep["observations"] if o["question_index"] == 0)
    assert obs["content_flags"] == ["no_answer"]
    log = {r["question_id"]: r for r in rep["match_log"]}
    assert log["q1"]["answer_detected"] is False and log["q2"]["status"] == "needs_review"
    assert log["q3"]["status"] == "not_detected" and log["q3"]["matched_text"] == ""
    # wording never claims a question was not asked
    nd = next(w for w in rep["warnings"] if w["code"] == "not_detected")["text"]["en"]
    assert "does not mean they were not asked" in nd
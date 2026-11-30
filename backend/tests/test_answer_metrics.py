from app.pipeline.answer_analysis import classify_question, compute_metrics, densest_cluster_start

from .conftest import words_from


def test_compute_metrics_timing_fillers_and_pauses():
    # question 0–2 s, reply starts at 4.5 s; one 1.5 s pause inside the answer
    words = words_from([
        ("What", 0.0, 0.3), ("is", 0.4, 0.6), ("your", 0.7, 1.0), ("weakness?", 1.1, 2.0),
        ("Umm", 4.5, 4.9), ("I", 5.0, 5.1), ("think", 5.2, 5.5), ("uh", 5.6, 5.8), ("details", 5.9, 6.4),
        ("matter", 7.9, 8.3), ("a", 8.4, 8.5), ("lot", 8.6, 9.0),
    ])
    speech = [(0.0, 2.0), (4.5, 6.4), (7.9, 9.0)]
    seg = {"index": 0, "q_start": 0.0, "q_end": 2.0, "a_start": 4.5, "a_end": 9.0}
    m = compute_metrics(seg, words, speech, None, None)
    assert m["word_count"] == 8
    assert abs(m["silence_before_s"] - 2.5) < 1e-6
    assert m["pause_count"] == 1 and abs(m["pause_total_s"] - 1.5) < 1e-6
    assert m["filler_count"] == 2 and m["fillers_per_100_words"] == 25.0
    # 8 words over (4.5 s − 1.5 s pause) = 160 wpm
    assert abs(m["speech_rate_wpm"] - 160.0) < 0.5
    assert m["head_movement"] is None and m["loudness_mean_db"] is None


def test_classify_question():
    assert classify_question("Tell me about a time you dealt with failure.") == "behavioral"
    assert classify_question("Why do you want to join our team?") == "personal"
    assert classify_question("Talk about a project you are proud of") == "technical"
    assert classify_question("كيف تتعامل مع ضغط العمل؟") == "behavioral"
    assert classify_question("Do you have any questions?") == "other"


def test_densest_cluster():
    assert densest_cluster_start([1, 30, 31, 32, 33, 80]) == 30
    assert densest_cluster_start([]) is None

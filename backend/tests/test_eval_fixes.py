"""Regression tests for the fixes chosen from the evaluation (eval/results/before_after.md)."""
from app.pipeline.change_detection import analyze
from app.pipeline.text_utils import build_sentences, mark_segment_breaks

from .conftest import words_from


def test_whisper_segment_start_splits_unpunctuated_turns():
    # Arabic transcripts often have no punctuation: answer end and next question used to merge into one sentence.
    words = words_from([("اتابع", 0.0, 0.4), ("الطلبات", 0.5, 0.9), ("كيف", 1.6, 1.9), ("تقيس", 2.0, 2.3),
                        ("النجاح", 2.4, 2.9)])
    assert len(build_sentences([dict(w) for w in words])) == 1  # gap 0.7 s < 1 s and no punctuation
    segments = [{"s": 0.0, "e": 0.9, "text": "اتابع الطلبات"}, {"s": 1.6, "e": 2.9, "text": "كيف تقيس النجاح"}]
    marked = mark_segment_breaks([dict(w) for w in words], segments)
    sents = build_sentences(marked)
    assert [s["text"] for s in sents] == ["اتابع الطلبات", "كيف تقيس النجاح"]
    assert mark_segment_breaks(marked, segments) == marked  # idempotent


def _q(i, **m):
    base = {"speech_rate_wpm": 150.0, "pauses_per_min": 0.0, "pause_count": 0, "silence_before_s": 0.8}
    base.update(m)
    return {"index": i, "metrics": base, "content": {}}


def test_speech_rate_needs_relative_difference():
    qs = [_q(0), _q(1, speech_rate_wpm=155.0), _q(2, speech_rate_wpm=148.0), _q(3, speech_rate_wpm=170.0),
          _q(4, speech_rate_wpm=152.0), _q(5, speech_rate_wpm=260.0)]
    flags = {pq["index"]: pq["flags"] for pq in analyze(qs)["per_question"]}
    assert "speech_rate_wpm" not in flags[3]           # +18 wpm is only ~12 % faster: normal variation
    assert flags[5].get("speech_rate_wpm") == "higher"  # +70 % is a clear change


def test_single_pause_in_short_answer_is_not_a_pattern():
    qs = [_q(0), _q(1), _q(2), _q(3, pauses_per_min=7.0, pause_count=1), _q(4, pauses_per_min=12.0, pause_count=4)]
    flags = {pq["index"]: pq["flags"] for pq in analyze(qs)["per_question"]}
    assert "pauses_per_min" not in flags[3]
    assert flags[4].get("pauses_per_min") == "higher"

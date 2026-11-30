import pytest

from app.pipeline.segment import heuristic_split, sanitize_user_segments, split
from app.pipeline.text_utils import build_sentences

from .conftest import timed_sentence, words_from


def _script(parts, gap=1.2):
    spec, t = [], 0.0
    for text in parts:
        w, t = timed_sentence(text, t)
        spec += w
        t += gap
    return words_from(spec)


def test_heuristic_split_english():
    words = _script([
        "Hello, thanks for coming.",
        "Can you introduce yourself?",
        "Sure. I am a computer science student. I like building web apps.",
        "What is your biggest weakness?",
        "Umm, I sometimes spend too long on details. For example in my last project I rewrote a module twice.",
        "How do you handle work pressure?",
        "I make a list and prioritize.",
    ])
    segs = heuristic_split(build_sentences(words))
    assert [s["question_text"] for s in segs] == [
        "Can you introduce yourself?", "What is your biggest weakness?", "How do you handle work pressure?"]
    assert segs[0]["a_start"] > segs[0]["q_end"]
    assert segs[1]["a_end"] < segs[2]["q_start"]
    assert [s["index"] for s in segs] == [0, 1, 2]


def test_heuristic_split_arabic_question_words_without_marks():
    words = _script([
        "حدثني عن نفسك من فضلك",
        "أنا طالب هندسة برمجيات وأحب العمل على المشاريع",
        "ما هي أكبر نقاط ضعفك",
        "يعني أحيانا أركز على التفاصيل كثيرا",
    ])
    segs = heuristic_split(build_sentences(words, max_gap_s=1.0))
    assert len(segs) == 2
    assert segs[1]["question_text"].startswith("ما هي")


def test_rhetorical_question_inside_answer_is_ignored():
    spec, t = [], 0.0
    w, t = timed_sentence("What motivates you in your work?", t); spec += w; t += 1.5
    # answer contains a rhetorical "why?" spoken without a pause
    w, t = timed_sentence("I enjoy solving problems. Why?", t); spec += w; t += 0.1
    w, t = timed_sentence("Because it feels useful to people.", t); spec += w
    segs = heuristic_split(build_sentences(words_from(spec)))
    assert len(segs) == 1


def test_split_without_key_uses_heuristic():
    words = _script(["What are your strengths?", "I communicate clearly and I learn fast."])
    segs, source = split(words)
    assert source == "heuristic" and len(segs) == 1


def test_no_questions():
    words = _script(["I am just talking.", "Nothing here is a question."])
    segs, _ = split(words)
    assert segs == []


def test_sanitize_user_segments():
    segs = sanitize_user_segments([
        {"q_start": 10, "q_end": 12, "a_start": 12.5, "a_end": 30, "question_text": "B"},
        {"q_start": 0, "q_end": 2, "a_start": 2.5, "a_end": 9},
    ], 60)
    assert [s["index"] for s in segs] == [0, 1] and segs[0]["q_start"] == 0
    with pytest.raises(ValueError):
        sanitize_user_segments([{"q_start": 0, "q_end": 5, "a_start": 4, "a_end": 9}], 60)
    # an entered question can be placed only once; the id is kept
    ok = sanitize_user_segments([{"q_start": 0, "q_end": 1, "a_start": 2, "a_end": 5, "question_id": "q3"}], 60)
    assert ok[0]["question_id"] == "q3"
    with pytest.raises(ValueError):
        sanitize_user_segments([{"q_start": 0, "q_end": 1, "a_start": 2, "a_end": 5, "question_id": "q3"},
                                {"q_start": 6, "q_end": 7, "a_start": 8, "a_end": 9, "question_id": "q3"}], 60)
    with pytest.raises(ValueError):
        sanitize_user_segments([{"q_start": 0, "q_end": 1, "a_start": 2, "a_end": 20},
                                {"q_start": 10, "q_end": 11, "a_start": 12, "a_end": 25}], 60)

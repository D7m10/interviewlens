"""Harder alignment cases: rephrasing, multi-sentence questions, no '?', out-of-order, Arabic, overlap,
no answer, ambiguity → needs review."""
from app.pipeline.align import align

from .conftest import timed_sentence, words_from


def _script(parts, gap=1.2, marks=False):
    """Timed words; with marks=True every part starts a new Whisper segment (``sb``), as transcribe() does."""
    spec, t, starts = [], 0.0, []
    for text in parts:
        starts.append(len(spec))
        w, t = timed_sentence(text, t)
        spec += w
        t += gap
    words = words_from(spec)
    if marks:
        for k in starts[1:]:
            words[k]["sb"] = True
    return words


def _run(entered, parts, **kw):
    segs, missing, _ = align(entered, _script(parts, **kw), use_embeddings=False, use_llm=False)
    return {s["question_id"]: s for s in segs if s["question_id"]}, segs, missing


EN = [
    {"id": "q1", "text": "Can you introduce yourself and your experience?"},
    {"id": "q2", "text": "Tell us about a time you met a tight deadline."},
    {"id": "q3", "text": "Which tools do you use to track your tasks?"},
]


def test_rephrased_and_multi_sentence_question():
    by_id, segs, missing = _run(EN, [
        "Hello, welcome.",
        "So first, please introduce yourself and tell us about your experience.",
        "I worked three years as an office assistant.",
        "Okay, thanks. Deadlines matter a lot here.",
        "Tell me about one time when you had a really tight deadline.",
        "Last spring I had two days to finish a report and I split it into small parts.",
        "What tools do you use to keep track of your tasks?",
        "I use Trello and a paper notebook.",
    ])
    assert missing == []
    assert by_id["q2"]["spoken_text"].startswith(("Okay", "Tell me"))  # the window may include the lead-in sentence
    assert "Tell me about one time" in by_id["q2"]["spoken_text"]
    assert by_id["q2"]["a_start"] > by_id["q2"]["q_end"]
    assert by_id["q1"]["match"]["confidence"] > 0


def test_question_without_question_mark_uses_whisper_segments():
    by_id, _, missing = _run(EN, [
        "please introduce yourself and your experience",
        "I worked three years as an office assistant",
        "tell us about a time you met a tight deadline",
        "last spring I finished a report in two days",
        "which tools do you use to track your tasks",
        "I use Trello",
    ], gap=0.7, marks=True)  # no punctuation, short gaps: only segment starts separate the turns
    assert missing == []
    assert by_id["q2"]["spoken_text"] == "tell us about a time you met a tight deadline"
    assert "Trello" not in by_id["q3"]["spoken_text"]


def test_out_of_order_questions_are_found_and_flagged():
    by_id, segs, missing = _run(EN, [
        "Can you introduce yourself and your experience?",
        "I worked three years as an office assistant.",
        "Which tools do you use to track your tasks?",
        "I use Trello and a notebook.",
        "Tell us about a time you met a tight deadline.",
        "Last spring I finished a report in two days.",
    ])
    assert missing == []
    assert by_id["q3"]["q_start"] < by_id["q2"]["q_start"]
    flagged = [q for q, s in by_id.items() if s["match"]["out_of_order"]]
    assert flagged and all(by_id[q]["match"]["status"] == "needs_review" for q in flagged)
    assert by_id["q1"]["match"]["status"] == "confirmed"


def test_arabic_transcript():
    ar = [{"id": "q1", "text": "عرّفنا بنفسك وبخبرتك في خدمة العملاء."},
          {"id": "q2", "text": "كيف تتعامل مع عميل غاضب؟"}]
    by_id, _, missing = _run(ar, [
        "أهلا بك. عرفنا بنفسك وبخبرتك في خدمة العملاء.",
        "عملت ثلاث سنوات في مركز اتصال.",
        "طيب، كيف تتعامل مع العميل الغاضب؟",
        "أستمع له ثم أراجع المشكلة معه.",
    ])
    assert missing == []
    assert "الغاضب" in by_id["q2"]["spoken_text"] and "أستمع" not in by_id["q2"]["spoken_text"]


def test_answer_that_repeats_the_question_is_not_taken_as_the_question():
    entered = [{"id": "q1", "text": "Why do you want to work in customer service?"}]
    by_id, _, _ = _run(entered, [
        "Why do you want to work in customer service?",
        "I want to work in customer service because I like helping people.",
    ])
    assert by_id["q1"]["spoken_text"] == "Why do you want to work in customer service?"
    assert "helping" not in by_id["q1"]["spoken_text"]


def test_no_answer_is_recorded_not_invented():
    by_id, _, _ = _run(EN, [
        "Can you introduce yourself and your experience?",
        "Tell us about a time you met a tight deadline.",
        "Last spring I finished a report in two days.",
    ])
    q1 = by_id["q1"]
    assert q1["answer_detected"] is False and q1["a_start"] == q1["a_end"] == q1["q_end"]
    assert by_id["q2"]["answer_detected"] is True


def test_near_tie_between_two_entered_questions_needs_review():
    # the spoken question fits both entered questions equally well
    entered = [{"id": "q1", "text": "Tell us about your experience in sales."},
               {"id": "q2", "text": "Tell us about your experience in support."}]
    by_id, _, _ = _run(entered, [
        "Tell us about your experience in this field.",
        "I worked in a shop for two years and served customers every day.",
    ])
    assert len(by_id) == 1
    (m,) = [s["match"] for s in by_id.values()]
    assert m["status"] == "needs_review" and m["margin"] < 0.08

from app.pipeline.align import align, monotonic_align, text_similarity

import numpy as np

from .conftest import timed_sentence, words_from

ENTERED = [
    {"id": "q1", "text": "Can you introduce yourself?"},
    {"id": "q2", "text": "Tell us about a time you dealt with an angry customer."},
    {"id": "q3", "text": "How do you prioritize many support tickets?"},
    {"id": "q4", "text": "Why do you want to work in customer service?"},
]


def _script(parts, gap=1.2):
    spec, t = [], 0.0
    for text in parts:
        w, t = timed_sentence(text, t)
        spec += w
        t += gap
    return words_from(spec)


def test_text_similarity_handles_paraphrase_and_arabic():
    assert text_similarity("Can you introduce yourself?", "So, can you introduce yourself please?") > 0.7
    assert text_similarity("Can you introduce yourself?", "I enjoy solving problems for people.") < 0.4
    assert text_similarity("عرّف بنفسك من فضلك", "طيب، عرف بنفسك من فضلك") > 0.7


def test_monotonic_alignment_keeps_order_and_skips_low_scores():
    S = np.array([[0.9, 0.1, 0.1, 0.1],
                  [0.1, 0.2, 0.1, 0.1],   # never matched well -> not detected
                  [0.1, 0.1, 0.1, 0.8]])
    assert monotonic_align(S, 0.45) == [0, None, 3]
    # a later question cannot be matched before an earlier one
    S2 = np.array([[0.2, 0.9], [0.9, 0.2]])
    m = monotonic_align(S2, 0.45)
    assert m.count(None) == 1


def test_align_found_missing_and_additional_questions():
    words = _script([
        "Hello and welcome.",
        "Can you introduce yourself?",
        "I am Sam and I worked two years in a call center.",
        "Tell us about a time you dealt with an angry customer.",
        "Customers are important and I am always nice to them.",
        "What hours are you available to work?",                 # extra question, not in the list
        "I can work mornings and some weekends.",
        "Why do you want to work in customer service?",
        "I like helping people solve their problems quickly.",
    ])
    segs, missing, source = align(ENTERED, words, use_embeddings=False, use_llm=False)
    assert source == "heuristic"
    assert missing == ["q3"]                                    # never asked
    entered = [s for s in segs if s["source"] == "entered"]
    assert [s["question_id"] for s in entered] == ["q1", "q2", "q4"]
    extra = [s for s in segs if s["source"] == "additional"]
    assert len(extra) == 1 and extra[0]["question_text"].startswith("What hours")
    # answers run until the next question block, never overlapping
    for a, b in zip(segs, segs[1:]):
        assert a["q_end"] <= a["a_start"] < a["a_end"] <= b["q_start"]
    q2 = next(s for s in segs if s["question_id"] == "q2")
    assert q2["question_text"] == ENTERED[1]["text"]           # company wording is the reference
    assert q2["a_end"] < extra[0]["q_start"]


def test_align_paraphrased_question():
    words = _script([
        "Okay so first, introduce yourself for us.",
        "I am a recent graduate.",
        "And how do you prioritize a lot of support tickets?",
        "I sort them by urgency.",
    ])
    segs, missing, _ = align(ENTERED, words, use_embeddings=False, use_llm=False)
    ids = [s["question_id"] for s in segs if s["source"] == "entered"]
    assert ids == ["q1", "q3"]
    assert set(missing) == {"q2", "q4"}


def test_align_empty_transcript():
    segs, missing, _ = align(ENTERED, [], use_embeddings=False, use_llm=False)
    assert segs == [] and missing == ["q1", "q2", "q3", "q4"]

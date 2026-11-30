from app.pipeline.answer_analysis import evaluate, point_coverage

POINTS = ["Describes a specific situation with a customer",
          "Explains what they did to calm the customer",
          "States the result"]


def _sents(*texts):
    return [{"text": t, "s": 10.0 + 5 * i} for i, t in enumerate(texts)]


def test_good_answer_covers_points():
    sents = _sents("For example, last month a customer called because his order was late.",
                   "I apologized, I checked the tracking and I offered free delivery to calm the customer.",
                   "As a result the customer stayed with us and thanked me.")
    cov = point_coverage(POINTS, sents, has_example=True)
    assert [c["status"] for c in cov] == ["covered", "covered", "covered"]
    assert cov[0]["time_s"] == 10.0 and cov[2]["time_s"] == 20.0
    assert cov[0]["quote"].startswith("For example")


def test_vague_answer_misses_specific_situation():
    sents = _sents("Umm, customers are important and I am always nice to them.",
                   "I think being calm is good.")
    cov = point_coverage(POINTS, sents, has_example=False)
    assert cov[0]["status"] == "not_covered" and cov[0]["time_s"] is None and cov[0]["quote"] == ""
    assert cov[2]["status"] != "covered"


def test_arabic_points():
    pts = ["يذكر موقفًا محددًا", "يوضح النتيجة"]
    sents = _sents("مثلاً مرة اتصل عميل غاضب بسبب تأخر الطلب", "في النهاية انحلت المشكلة وشكرني العميل")
    cov = point_coverage(pts, sents, has_example=True)
    assert cov[0]["status"] == "covered" and cov[1]["status"] == "covered"


def test_no_points_and_offline_evaluate():
    assert point_coverage([], _sents("anything"), True) == []
    items = [{"index": 0, "question": "Tell us about a time you dealt with an angry customer.",
              "question_type": "behavioral", "expected_points": POINTS,
              "answer": "Umm, customers are important and I am always nice to them.",
              "sentences": _sents("Umm, customers are important and I am always nice to them."),
              "metrics": {"word_count": 12, "answer_duration_s": 8, "fillers_per_100_words": 8.3, "pauses_per_min": 0}}]
    out, source = evaluate(items, {"job_title": "Customer Service Specialist"})
    assert source == "heuristic"
    c = out[0]
    assert c["question_type"] == "behavioral"
    assert len(c["points"]) == 3 and c["points"][0]["status"] == "not_covered"
    assert c["summary"] and c["summary_source"] == "excerpt"
    assert "decision" not in c and "score" not in c

import math

from app.pipeline.change_detection import analyze, flag, indicator, robust_z, trends


def test_robust_z_basic():
    zs, med, scale = robust_z([1.0, 1.2, 1.1, 0.9, 3.8])
    assert med == 1.1
    assert math.isclose(scale, 1.4826 * 0.1, rel_tol=1e-6)
    assert zs[4] > 10  # the long silence is a clear outlier
    assert abs(zs[2]) < 1e-9


def test_robust_z_mad_zero_guard():
    zs, med, scale = robust_z([1.0, 1.0, 1.0, 1.0, 4.0])
    assert med == 1.0
    assert scale > 0  # fell back to mean absolute deviation
    assert zs[4] > 1.5 and zs[0] == 0


def test_robust_z_all_equal_and_none():
    zs, med, scale = robust_z([2.0, 2.0, None, 2.0])
    assert zs == [0.0, 0.0, None, 0.0]
    assert scale == 0
    assert robust_z([None, None])[1] is None


def test_flag_needs_both_z_and_meaningful_diff():
    assert flag(3.8, 1.1, 18.0, 1.0, 1.5) == "higher"
    assert flag(1.5, 1.1, 2.7, 1.0, 1.5) is None       # z high but diff only 0.4 s
    assert flag(160, 140, 1.2, 15, 1.5) is None         # diff big but z low
    assert flag(100, 140, -3.0, 15, 1.5) == "lower"
    assert flag(None, 1, 2, 1, 1.5) is None


def test_indicator():
    assert indicator(3.0, 1.0, 2.0, 1.0) == "up"
    assert indicator(1.0, 1.0, 0.0, 1.0) == "same"
    assert indicator(None, 1.0, 0.0, 1.0) == "na"


def _q(i, **metrics):
    return {"index": i, "metrics": metrics, "content": {"question_type": "personal", "organization": "organized"}}


def test_analyze_flags_outlier_answer_only():
    qs = [_q(0, silence_before_s=1.2, speech_rate_wpm=140),
          _q(1, silence_before_s=0.4, speech_rate_wpm=150),
          _q(2, silence_before_s=3.8, speech_rate_wpm=110),
          _q(3, silence_before_s=0.6, speech_rate_wpm=145),
          _q(4, silence_before_s=0.9, speech_rate_wpm=142)]
    out = analyze(qs, 1.5)
    assert out["baseline"]["silence_before_s"] == 0.9
    flagged = {pq["index"]: pq["flags"] for pq in out["per_question"]}
    assert flagged[2] == {"silence_before_s": "higher", "speech_rate_wpm": "lower"}
    assert flagged[0] == {} and flagged[4] == {}


def test_analyze_needs_three_answers():
    qs = [_q(0, silence_before_s=0.5), _q(1, silence_before_s=5.0)]
    out = analyze(qs)
    assert not out["enough_data"]
    assert all(not pq["flags"] for pq in out["per_question"])


def test_trends_progression_and_start_end():
    qs = [_q(i, silence_before_s=0.5 + i * 0.6, speech_rate_wpm=140 + (i % 2)) for i in range(6)]
    t = trends(qs)
    prog = {p["metric"]: p for p in t["progression"]}
    assert "silence_before_s" in prog and prog["silence_before_s"]["direction"] == "increase"
    assert "speech_rate_wpm" not in prog  # no clear change
    sve = {r["metric"]: r for r in t["start_vs_end"]["metrics"]}
    assert sve["silence_before_s"]["changed"] is True
    assert sve["speech_rate_wpm"]["changed"] is False


def test_trends_question_type_comparison():
    qs = []
    for i in range(4):
        q = _q(i, speech_rate_wpm=170 if i % 2 else 120)
        q["content"]["question_type"] = "technical" if i % 2 else "personal"
        qs.append(q)
    t = trends(qs)
    assert any(c["metric"] == "speech_rate_wpm" for c in t["type_comparisons"])
    assert t["by_type"]["technical"]["count"] == 2

from app.config import DEFAULT_FILLERS_AR, DEFAULT_FILLERS_EN
from app.pipeline.text_utils import count_fillers, normalize_ar, normalize_token

FILLERS = DEFAULT_FILLERS_EN + DEFAULT_FILLERS_AR


def test_english_fillers():
    words = "Umm, so I think, uh, you know, it was like really hard. Hmmm.".split()
    count, hits = count_fillers(words, FILLERS)
    # umm, uh, you know, like, hmmm
    assert count == 5
    assert hits[0] == 0


def test_like_as_verb_not_counted():
    count, _ = count_fillers("I like Python and I would like to learn Rust".split(), FILLERS)
    assert count == 0


def test_elongated_english():
    count, _ = count_fillers(["Uhhh", "ummmm", "errm", "mmm"], FILLERS)
    assert count == 4


def test_arabic_fillers():
    words = "اممم يعني أنا آآ اشتغلت على مشروع، طيب، يعني كان صعب".split()
    count, _ = count_fillers(words, FILLERS)
    # اممم، يعني، آآ، طيب، يعني
    assert count == 5


def test_arabic_or_not_counted():
    # "أم" means "or" — must not be counted as a hesitation
    count, _ = count_fillers("هل تفضل العمل الفردي أم الجماعي".split(), FILLERS)
    assert count == 0


def test_normalization():
    assert normalize_ar("آآ") == "اا"
    assert normalize_token("Umm,") == "umm"
    assert normalize_token("مثلاً") == "مثلا"

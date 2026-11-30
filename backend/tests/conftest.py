import os
import sys
import tempfile
from pathlib import Path

# Isolate test data and force offline mode before the app settings are created.
_TMP = tempfile.mkdtemp(prefix="interviewlens-tests-")
os.environ["DATA_DIR"] = _TMP
os.environ["GEMINI_API_KEY"] = ""
os.environ["SERVE_FRONTEND"] = "0"

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

# Deterministic, offline tests: use text similarity instead of the embedding model.
from app.pipeline import embeddings  # noqa: E402

embeddings.set_enabled(False)


def words_from(spec):
    """Build timed words: spec = [(text, start, end), ...]."""
    return [{"w": t, "s": s, "e": e, "p": 0.95} for t, s, e in spec]


def timed_sentence(text: str, start: float, word_dur: float = 0.3):
    """Turn a sentence into evenly spaced timed words; returns (words, end_time)."""
    out, t = [], start
    for tok in text.split():
        out.append((tok, round(t, 3), round(t + word_dur - 0.05, 3)))
        t += word_dur
    return out, t

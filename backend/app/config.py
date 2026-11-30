"""Application settings, read from environment variables or ``backend/.env``.

Nothing secret is ever hard-coded; ``GEMINI_API_KEY`` is optional and the
pipeline falls back to offline heuristics when it is missing.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

BACKEND_DIR = Path(__file__).resolve().parent.parent

# Hard rules shared by the LLM system prompt, docs and UI.
HARD_RULES = """\
- NEVER judge lying, honesty, confidence, personality, emotions, stress, or job suitability.
- NEVER output hire / no-hire, an overall candidate score, or a ranking of candidates. The human evaluator decides.
- NO facial-expression or emotion recognition.
- Describe only observable patterns (what was said, timing, structure), never psychological meaning.
- Every statement must be grounded in the transcript text you are given."""

DEFAULT_FILLERS_EN = [
    "um", "umm", "ummm", "uh", "uhh", "uhm", "er", "erm", "ah", "hmm", "hm", "mm", "mmm",
    "like", "you know", "i mean", "basically", "kind of", "sort of",
]
# Arabic fillers (normalized form, see change_detection.normalize_ar). Elongated variants
# such as "اممممم" / "آآآ" / "ممم" are matched by regex in answer metrics.
# "ام" (= "or") is deliberately excluded.
DEFAULT_FILLERS_AR = ["يعني", "طيب", "اه", "اا", "امم", "مم", "اممم"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(BACKEND_DIR / ".env"), env_file_encoding="utf-8", extra="ignore")

    gemini_api_key: str = ""
    gemini_model: str = "gemini-3.8-flash"
    gemini_fallback_model: str = "gemini-3.1-flash-lite"  # used when the main model is overloaded / unavailable
    whisper_model: str = "small"
    whisper_device: str = "auto"
    whisper_compute_type: str = "int8"

    data_dir: Path = BACKEND_DIR / "data"
    models_dir: Path = BACKEND_DIR / "models"
    demo_dir: Path = BACKEND_DIR / "demo_data"

    max_upload_mb: int = 500
    video_fps: float = 5.0
    pause_min_s: float = 0.7
    z_threshold: float = 1.5
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    fillers_en: list[str] = DEFAULT_FILLERS_EN
    fillers_ar: list[str] = DEFAULT_FILLERS_AR

    @property
    def jobs_dir(self) -> Path:
        return self.data_dir / "jobs"


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    s.jobs_dir.mkdir(parents=True, exist_ok=True)
    s.models_dir.mkdir(parents=True, exist_ok=True)
    return s

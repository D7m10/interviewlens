"""Multilingual sentence embeddings (paraphrase-multilingual-MiniLM-L12-v2), loaded lazily.

``embed`` returns L2-normalized vectors, or ``None`` when the model cannot be
loaded (offline first run, etc.) so callers fall back to text similarity.
"""
from __future__ import annotations

import logging
from functools import lru_cache

import numpy as np

from ..config import get_settings

log = logging.getLogger(__name__)
MODEL_NAME = "paraphrase-multilingual-MiniLM-L12-v2"
_disabled = False


@lru_cache(maxsize=1)
def _model():
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(MODEL_NAME, cache_folder=str(get_settings().models_dir / "sentence-transformers"))


def embed(texts: list[str]) -> np.ndarray | None:
    global _disabled
    if _disabled or not texts:
        return None
    try:
        return np.asarray(_model().encode([t[:2000] for t in texts], normalize_embeddings=True, show_progress_bar=False))
    except Exception as e:  # pragma: no cover - depends on environment
        log.warning("embedding model unavailable (%s); using text similarity", e)
        _disabled = True
        return None


def set_enabled(enabled: bool) -> None:
    """Tests disable embeddings for deterministic, offline runs."""
    global _disabled
    _disabled = not enabled

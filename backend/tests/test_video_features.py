import numpy as np

from app.pipeline import video_features
from app.pipeline.change_detection import METRIC_SPECS, TREND_METRICS
from app.pipeline.report import METRIC_NAMES, TEMPLATES


def _frames(n: int = 50) -> dict[str, np.ndarray]:
    t = np.arange(n, dtype=np.float32) / 5.0
    rng = np.random.default_rng(0)
    f = {"t": t}
    for name in video_features.FIELDS[1:]:
        f[name] = (0.5 + 0.01 * rng.standard_normal(n)).astype(np.float32)
    f["lsh_x"] += 0.1
    f["rsh_x"] -= 0.1
    return f


def test_pose_only_fields_and_models():
    # Gaze / head direction was removed: no face model and no yaw/pitch columns.
    assert "yaw" not in video_features.FIELDS and "pitch" not in video_features.FIELDS
    assert list(video_features.MODEL_URLS) == ["pose_landmarker_lite.task"]


def test_aggregate_has_movement_metrics_but_no_gaze():
    out = video_features.aggregate(_frames(), 1.0, 9.0)
    assert set(out) == {"head_movement", "posture_shift_events", "posture_shift_per_min",
                        "repetitive_movement_count", "repetitive_movement_per_min"}
    assert out["head_movement"] is not None and out["repetitive_movement_count"] is not None


def test_no_gaze_anywhere_in_report_vocabulary():
    names = set(METRIC_SPECS) | set(TREND_METRICS) | set(METRIC_NAMES) | {m for m, _ in TEMPLATES}
    assert not any("gaze" in n for n in names)

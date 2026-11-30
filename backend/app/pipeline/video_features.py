"""Stage 5 — body-language *observable indicators* with OpenCV + MediaPipe Tasks.

Samples the video at 5 fps and runs the Pose Landmarker and Face Landmarker
(only landmark geometry + head-pose matrix; blendshapes / expressions are
deliberately disabled — no facial-expression or emotion recognition).

Per answer we compute:
    head_movement              mean frame-to-frame nose displacement (% of frame)
    posture_shift_events       shoulder-midpoint shifts > 25% of shoulder width vs. the previous 2 s
    gaze_away_ratio            share of frames where head yaw/pitch is far from the person's usual direction
    repetitive_movement_count  peaks in head+wrist motion speed (above the person's own typical motion)

These are reported as observable movement only, never as psychological meaning.
"""
from __future__ import annotations

import logging
import urllib.request
from pathlib import Path
from typing import Callable

import numpy as np

from ..config import get_settings

log = logging.getLogger(__name__)

MODEL_URLS = {
    "pose_landmarker_lite.task":
        "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/latest/pose_landmarker_lite.task",
    "face_landmarker.task":
        "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/latest/face_landmarker.task",
}

FIELDS = ["t", "nose_x", "nose_y", "lsh_x", "lsh_y", "rsh_x", "rsh_y", "lw_x", "lw_y", "rw_x", "rw_y", "yaw", "pitch"]


def ensure_models() -> dict[str, Path]:
    """Download the MediaPipe .task files into backend/models/ on first run."""
    d = get_settings().models_dir
    d.mkdir(parents=True, exist_ok=True)
    paths = {}
    for name, url in MODEL_URLS.items():
        p = d / name
        if not p.exists() or p.stat().st_size < 1000:
            log.info("downloading %s", name)
            tmp = p.with_suffix(".part")
            urllib.request.urlretrieve(url, tmp)
            tmp.replace(p)
        paths[name] = p
    return paths


def _head_angles(matrix: np.ndarray) -> tuple[float, float]:
    r = np.asarray(matrix)[:3, :3]
    yaw = float(np.degrees(np.arcsin(np.clip(r[0, 2], -1.0, 1.0))))
    pitch = float(np.degrees(np.arctan2(-r[1, 2], r[1, 1])))
    return yaw, pitch


def compute_frames(video_path: Path, on_progress: Callable[[float], None] | None = None) -> dict[str, np.ndarray] | None:
    """Return frame-level landmark arrays (NaN where nothing detected), or None if unreadable."""
    import cv2
    import mediapipe as mp
    from mediapipe.tasks.python import BaseOptions, vision

    models = ensure_models()
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        log.warning("OpenCV could not open video; skipping video metrics")
        return None
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    if not np.isfinite(fps) or fps <= 0 or fps > 240:
        fps = 25.0
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    step = 1.0 / get_settings().video_fps

    pose = vision.PoseLandmarker.create_from_options(vision.PoseLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=models["pose_landmarker_lite.task"].read_bytes()),
        running_mode=vision.RunningMode.VIDEO, num_poses=1))
    face = vision.FaceLandmarker.create_from_options(vision.FaceLandmarkerOptions(
        base_options=BaseOptions(model_asset_buffer=models["face_landmarker.task"].read_bytes()),
        running_mode=vision.RunningMode.VIDEO, num_faces=1,
        output_face_blendshapes=False, output_facial_transformation_matrixes=True))

    rows: list[list[float]] = []
    idx, next_t = 0, 0.0
    try:
        while True:
            ok = cap.grab()
            if not ok:
                break
            t = idx / fps
            idx += 1
            if t + 1e-6 < next_t:
                continue
            next_t += step
            ok, frame = cap.retrieve()
            if not ok:
                continue
            h, w = frame.shape[:2]
            if w > 640:
                frame = cv2.resize(frame, (640, int(h * 640 / w)))
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=np.ascontiguousarray(rgb))
            ts = int(t * 1000)
            row = [t] + [np.nan] * (len(FIELDS) - 1)
            pr = pose.detect_for_video(img, ts)
            if pr.pose_landmarks:
                lm = pr.pose_landmarks[0]

                def vis(i: int) -> bool:
                    return (getattr(lm[i], "visibility", 1.0) or 0) >= 0.5

                row[1], row[2] = lm[0].x, lm[0].y
                if vis(11) and vis(12):
                    row[3], row[4], row[5], row[6] = lm[11].x, lm[11].y, lm[12].x, lm[12].y
                if vis(15):
                    row[7], row[8] = lm[15].x, lm[15].y
                if vis(16):
                    row[9], row[10] = lm[16].x, lm[16].y
            fr = face.detect_for_video(img, ts)
            if fr.face_landmarks:
                nose = fr.face_landmarks[0][1]
                row[1], row[2] = nose.x, nose.y
                if fr.facial_transformation_matrixes:
                    row[11], row[12] = _head_angles(fr.facial_transformation_matrixes[0])
            rows.append(row)
            if on_progress and total:
                on_progress(min(1.0, idx / total))
    finally:
        cap.release()
        pose.close()
        face.close()
    if len(rows) < 3:
        return None
    arr = np.array(rows, dtype=np.float32)
    log.info("video frames sampled: %d", len(arr))
    return {f: arr[:, i] for i, f in enumerate(FIELDS)}


def _speed(x: np.ndarray, y: np.ndarray) -> np.ndarray:
    d = np.sqrt(np.diff(x) ** 2 + np.diff(y) ** 2)
    return np.concatenate([[np.nan], d])


def _mad(x: np.ndarray) -> float:
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return 0.0
    return float(np.median(np.abs(x - np.median(x))))


def aggregate(frames: dict[str, np.ndarray] | None, start: float, end: float) -> dict[str, float | None]:
    empty = {"head_movement": None, "posture_shift_events": None, "posture_shift_per_min": None,
             "gaze_away_ratio": None, "repetitive_movement_count": None, "repetitive_movement_per_min": None}
    if frames is None:
        return empty
    from scipy.signal import find_peaks

    t = frames["t"]
    mask = (t >= start) & (t <= end)
    if mask.sum() < 3:
        return empty
    minutes = max((end - start) / 60.0, 1e-6)
    out = dict(empty)

    # Head movement (global speed series, then restricted to answer frames)
    head_speed = _speed(frames["nose_x"], frames["nose_y"])
    hs = head_speed[mask]
    hs = hs[np.isfinite(hs)]
    if len(hs):
        out["head_movement"] = round(float(np.mean(hs)) * 100, 3)

    # Posture shifts: shoulder midpoint vs. its median over the previous 2 s
    mx = (frames["lsh_x"] + frames["rsh_x"]) / 2
    my = (frames["lsh_y"] + frames["rsh_y"]) / 2
    width = np.sqrt((frames["lsh_x"] - frames["rsh_x"]) ** 2 + (frames["lsh_y"] - frames["rsh_y"]) ** 2)
    idx = np.where(mask)[0]
    if np.isfinite(mx[idx]).sum() >= 3:
        fps = 1.0 / max(np.median(np.diff(t)), 1e-3)
        win = max(2, int(2 * fps))
        events, last_event_t, above_prev = 0, -1e9, False
        for i in idx:
            lo = max(0, i - win)
            if i - lo < 2 or not np.isfinite(mx[i]):
                continue
            ref_x, ref_y = np.nanmedian(mx[lo:i]), np.nanmedian(my[lo:i])
            sw = np.nanmedian(width[lo:i + 1])
            if not (np.isfinite(ref_x) and np.isfinite(sw)) or sw <= 0:
                continue
            above = np.hypot(mx[i] - ref_x, my[i] - ref_y) > 0.25 * sw
            if above and not above_prev and t[i] - last_event_t >= 1.0:
                events += 1
                last_event_t = t[i]
            above_prev = above
        out["posture_shift_events"] = events
        out["posture_shift_per_min"] = round(events / minutes, 2)

    # Gaze approximation: head direction far from the person's usual (median) direction
    yaw, pitch = frames["yaw"], frames["pitch"]
    valid = np.isfinite(yaw) & np.isfinite(pitch)
    if valid.sum() >= 3 and (valid & mask).sum() >= 3:
        my_, mp_ = np.median(yaw[valid]), np.median(pitch[valid])
        sel = valid & mask
        away = (np.abs(yaw[sel] - my_) > 20) | (np.abs(pitch[sel] - mp_) > 15)
        out["gaze_away_ratio"] = round(float(away.mean()), 3)

    # Repetitive movement: peaks of head+wrist speed above the person's own typical motion
    speeds = [head_speed, _speed(frames["lw_x"], frames["lw_y"]), _speed(frames["rw_x"], frames["rw_y"])]
    stack = np.vstack(speeds)
    with np.errstate(all="ignore"):
        motion = np.nanmean(stack, axis=0)
    motion = np.nan_to_num(motion, nan=0.0)
    thr = max(float(np.median(motion)) + 3 * 1.4826 * _mad(motion), 0.01)
    seg = motion[mask]
    peaks, _ = find_peaks(seg, height=thr, distance=2)
    out["repetitive_movement_count"] = int(len(peaks))
    out["repetitive_movement_per_min"] = round(len(peaks) / minutes, 2)
    return out


def save_frames(path: Path, frames: dict[str, np.ndarray]) -> None:
    np.savez_compressed(path, **frames)


def load_frames(path: Path) -> dict[str, np.ndarray] | None:
    if not path.exists():
        return None
    with np.load(path) as z:
        return {k: z[k] for k in z.files}

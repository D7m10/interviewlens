"""Generate the labeled synthetic evaluation set (15 clearly fictional interviews) with Windows TTS.

    backend\\.venv\\Scripts\\python.exe eval\\make_cases.py            # all 15 cases + the user-test demo recording
    backend\\.venv\\Scripts\\python.exe eval\\make_cases.py --only c07  # one case

For every case in eval/cases_def.py this writes eval/cases/<case_id>/:
    questions.json   job info + 4-6 entered questions with expected points (what the evaluator types in)
    script.json      every spoken turn with speaker, voice, text and exact start/end time in the recording
    truth.json       ground truth: asked?, true start time, answered yes/partial/no, off_topic, has_example,
                     each expected point yes/partial/no, intentional behavioral changes
    interview.wav    16 kHz mono audio   (git-ignored)
    interview.mp4    same audio + a static title image  (git-ignored)

Voices (Windows OneCore TTS): Arabic interviewer "Naayf" (ar-SA), candidate "Hoda" (ar-EG);
English interviewer "David" (en-US), candidate "Zira" (en-US). Generated media is never committed.
"""
from __future__ import annotations

import argparse
import json
import random
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf

EVAL = Path(__file__).resolve().parent
ROOT = EVAL.parent
sys.path.insert(0, str(EVAL))
sys.path.insert(0, str(ROOT / "backend"))

from cases_def import CASES  # noqa: E402

SR = 16000
VOICES = {"ar": {"interviewer": "Naayf", "candidate": "Hoda"}, "en": {"interviewer": "David", "candidate": "Zira"}}
TTS_PS1 = EVAL / "tts_windows.ps1"

# A short demo for the moderated user test (eval/user_test): Customer Service Specialist, 4 questions.
# Question 3 is answered only in general terms (no specific example) so the participant has to look at the evidence.
USER_TEST_CASE = {
    "id": "user_test_demo", "lang": "en", "format": "mp4",
    "description": "User-test demo recording (fictional): Customer Service Specialist, 4 questions; q3 answered only partially.",
    "job_title": "Customer Service Specialist",
    "criteria": "Clear communication and ownership of customer issues.",
    "questions": [
        {"id": "q1", "text": "Can you introduce yourself and your customer service experience?", "type": "personal",
         "expected_points": ["Mentions customer-facing experience", "Mentions communication skills"]},
        {"id": "q2", "text": "How do you prioritize when many customers are waiting?", "type": "behavioral",
         "expected_points": ["Explains a prioritization method", "Mentions keeping customers informed"]},
        {"id": "q3", "text": "Tell us about a time you dealt with an angry customer.", "type": "behavioral",
         "expected_points": ["Describes a specific situation", "Explains what they did", "States the result"]},
        {"id": "q4", "text": "Why do you want to work in customer service with us?", "type": "personal",
         "expected_points": ["Connects motivation to the role", "Mentions something specific about the company"]},
    ],
    "turns": [],
}
_UT = USER_TEST_CASE
from cases_def import A, Q  # noqa: E402

_UT["turns"] = [
    Q("q1", "Thanks for joining us. Can you introduce yourself and your customer service experience?"),
    A("I worked for two years at a telecom call center, answering billing questions by phone and chat. I like explaining "
      "things in simple words and I always follow up until the issue is closed.", points=["yes", "yes"]),
    Q("q2", "How do you prioritize when many customers are waiting?"),
    A("First I handle customers whose service is completely down. Then I answer the quick questions so the queue moves, and I "
      "tell waiting customers how long it will take.", points=["yes", "yes"]),
    Q("q3", "Tell us about a time you dealt with an angry customer."),
    A("Umm, angry customers are normal in this job. I always try to stay calm and polite, and, uh, I listen to them. It is "
      "important to be professional.", answered="partial", points=["no", "partial", "no"], has_example=False,
      changes=["fillers"], silence=2.5),
    Q("q4", "Why do you want to work in customer service with us?"),
    A("I enjoy solving problems for people, and I read that your team supports customers in Arabic and English, which I both speak.",
      points=["yes", "yes"]),
]


# ---------------------------------------------------------------- audio helpers

def tts_batch(items: list[dict], workdir: Path) -> None:
    jobs = workdir / "tts_jobs.json"
    jobs.write_text(json.dumps(items, ensure_ascii=False), encoding="utf-8")
    proc = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(TTS_PS1), "-Jobs", str(jobs)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(f"TTS failed: {proc.stderr[-2000:]}")


def load_mono16k(path: Path) -> np.ndarray:
    y, sr = sf.read(str(path), dtype="float32", always_2d=True)
    y = y.mean(axis=1)
    if sr != SR:
        from scipy.signal import resample_poly
        from math import gcd

        g = gcd(sr, SR)
        y = resample_poly(y, SR // g, sr // g).astype(np.float32)
    return y


def trim(y: np.ndarray, thr_db: float = -40.0, margin_s: float = 0.03) -> np.ndarray:
    """Remove leading/trailing TTS silence so the recorded start times are exact."""
    hop = int(0.01 * SR)
    frames = np.array([np.sqrt(np.mean(y[i:i + hop] ** 2) + 1e-12) for i in range(0, max(1, len(y) - hop), hop)])
    db = 20 * np.log10(frames / (frames.max() + 1e-12))
    on = np.where(db > thr_db)[0]
    if len(on) == 0:
        return y
    a = max(0, on[0] * hop - int(margin_s * SR))
    b = min(len(y), (on[-1] + 1) * hop + int(margin_s * SR))
    return y[a:b]


def add_noise(y: np.ndarray, snr_db: float, rng: np.random.Generator) -> np.ndarray:
    """Colored (pinkish) background noise plus a little hum at the given speech-to-noise ratio."""
    white = rng.standard_normal(len(y)).astype(np.float32)
    spec = np.fft.rfft(white)
    f = np.fft.rfftfreq(len(y), 1 / SR)
    spec /= np.sqrt(np.maximum(f, 20.0))
    noise = np.fft.irfft(spec, n=len(y)).astype(np.float32)
    t = np.arange(len(y)) / SR
    noise += 0.3 * noise.std() * np.sin(2 * np.pi * 50 * t).astype(np.float32)
    speech_power = np.mean(y[np.abs(y) > 0.01] ** 2) if np.any(np.abs(y) > 0.01) else np.mean(y ** 2)
    noise *= np.sqrt(speech_power / (10 ** (snr_db / 10)) / (np.mean(noise ** 2) + 1e-12))
    out = y + noise
    return (out / max(1.0, np.abs(out).max() / 0.98)).astype(np.float32)


def ffmpeg_exe() -> str:
    from app.pipeline.extract import ffmpeg_exe as fx

    return fx()


def title_image(path: Path, case: dict) -> None:
    from PIL import Image, ImageDraw

    img = Image.new("RGB", (640, 360), (11, 42, 91))
    d = ImageDraw.Draw(img)
    lines = ["InterviewLens evaluation", "SYNTHETIC / FICTIONAL interview", f"case: {case['id']}",
             f"job: {case['job_title'] if case['lang'] == 'en' else '(Arabic)'}", "Generated with text-to-speech.",
             "No real person is shown or heard."]
    for i, line in enumerate(lines):
        d.text((40, 60 + i * 40), line, fill=(230, 240, 255))
    img.save(path)


def make_mp4(wav: Path, img: Path, out: Path) -> None:
    proc = subprocess.run([ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", "-loop", "1", "-framerate", "5",
                           "-i", str(img), "-i", str(wav), "-c:v", "libx264", "-tune", "stillimage", "-pix_fmt", "yuv420p",
                           "-r", "5", "-c:a", "aac", "-b:a", "96k", "-shortest", str(out)],
                          capture_output=True, text=True, encoding="utf-8", errors="replace")
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr[-2000:])


# ---------------------------------------------------------------- build one case

def build_case(case: dict, out_dir: Path) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    rng = random.Random(zlib.crc32(case["id"].encode()))
    questions = {
        "job_title": case["job_title"], "language": case["lang"],
        "candidate_label": "Fictional candidate (synthetic)", "criteria": case.get("criteria", ""),
        "consent": True, "questions": case["questions"],
    }
    (out_dir / "questions.json").write_text(json.dumps(questions, ensure_ascii=False, indent=2), encoding="utf-8")

    if case["format"] == "corrupt":
        # Random bytes with a fake "ftyp" header: looks like an .mp4 by name, but is not decodable.
        nrng = np.random.default_rng(15)
        blob = b"\x00\x00\x00\x18ftypmp42" + nrng.integers(0, 256, 200_000, dtype=np.uint8).tobytes()
        (out_dir / "interview.mp4").write_bytes(blob)
        truth = {"case_id": case["id"], "lang": case["lang"], "format": "corrupt", "expect_error": True,
                 "description": case["description"], "source_file": "interview.mp4",
                 "questions": [{"id": qq["id"], "asked": False} for qq in case["questions"]], "extra_questions": []}
        (out_dir / "script.json").write_text(json.dumps({"turns": [], "note": "corrupted file, no audio"}, indent=2), encoding="utf-8")
        (out_dir / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
        return truth

    voices = VOICES[case["lang"]]
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        items = []
        for k, turn in enumerate(case["turns"]):
            items.append({"text": turn["text"], "voice": voices[turn["speaker"]], "out": str(td / f"{k:03d}.wav"),
                          "rate": turn.get("rate") or 1.0})
        tts_batch(items, td)
        clips = [trim(load_mono16k(Path(it["out"]))) for it in items]

    audio = [np.zeros(int(1.0 * SR), dtype=np.float32)]
    t = 1.0
    script, truth_q, extras = [], {}, []
    current = None
    for k, (turn, clip) in enumerate(zip(case["turns"], clips)):
        if turn["speaker"] == "interviewer":
            gap = turn.get("gap") or (rng.uniform(1.1, 1.6) if k > 0 else 0.0)
        else:
            gap = turn.get("silence") or rng.uniform(0.6, 1.0)
        audio.append(np.zeros(int(gap * SR), dtype=np.float32))
        t += int(gap * SR) / SR
        start, end = t, t + len(clip) / SR
        audio.append(clip)
        t = end
        script.append({"turn": k, "speaker": turn["speaker"], "voice": voices[turn["speaker"]],
                       "rate": turn.get("rate") or 1.0, "start_s": round(start, 3), "end_s": round(end, 3),
                       "asks": turn.get("asks") if turn["speaker"] == "interviewer" else None, "text": turn["text"]})
        if turn["speaker"] == "interviewer":
            if turn["asks"]:
                current = truth_q[turn["asks"]] = {"id": turn["asks"], "asked": True, "asked_text": turn["text"],
                                                   "start_s": round(start, 3), "end_s": round(end, 3)}
            else:
                current = {"text": turn["text"], "start_s": round(start, 3), "end_s": round(end, 3)}
                extras.append(current)
        else:
            current.update({"answer_start_s": round(start, 3), "answer_end_s": round(end, 3),
                            "silence_before_s": round(gap, 3)})
            if "id" in current:
                current.update({"answered": turn["answered"], "off_topic": turn["off_topic"],
                                "has_example": turn["has_example"], "points": turn["points"],
                                "changes": turn["changes"]})
    audio.append(np.zeros(int(1.0 * SR), dtype=np.float32))
    y = np.concatenate(audio)
    if case.get("noise_snr_db") is not None:
        y = add_noise(y, case["noise_snr_db"], np.random.default_rng(8))
    y = (y / max(1.0, np.abs(y).max() / 0.98)).astype(np.float32)
    wav = out_dir / "interview.wav"
    sf.write(str(wav), y, SR, subtype="PCM_16")

    src = "interview.wav"
    if case["format"] == "mp4":
        img = out_dir / "title.png"
        title_image(img, case)
        make_mp4(wav, img, out_dir / "interview.mp4")
        img.unlink()
        src = "interview.mp4"

    for qq in case["questions"]:
        n = len(qq["expected_points"])
        tq = truth_q.get(qq["id"])
        if tq and len(tq["points"]) != n:
            raise ValueError(f"{case['id']} {qq['id']}: {len(tq['points'])} point labels for {n} expected points")
    truth = {
        "case_id": case["id"], "lang": case["lang"], "format": case["format"], "expect_error": False,
        "description": case["description"], "source_file": src, "duration_s": round(len(y) / SR, 2),
        "noise_snr_db": case.get("noise_snr_db"),
        "asked_order": [s["asks"] or "extra" for s in script if s["speaker"] == "interviewer"],
        "questions": [truth_q.get(qq["id"], {"id": qq["id"], "asked": False}) for qq in case["questions"]],
        "extra_questions": extras,
    }
    (out_dir / "script.json").write_text(json.dumps({"voices": voices, "turns": script}, ensure_ascii=False, indent=2),
                                         encoding="utf-8")
    (out_dir / "truth.json").write_text(json.dumps(truth, ensure_ascii=False, indent=2), encoding="utf-8")
    return truth


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--only", help="comma-separated case id prefixes (e.g. c01,c07)")
    ap.add_argument("--no-user-test", action="store_true", help="skip the user-test demo recording")
    ap.add_argument("--user-test-only", action="store_true", help="only build eval/user_test/demo (the user-test recording)")
    args = ap.parse_args()
    only = [s.strip() for s in args.only.split(",")] if args.only else None
    for case in ([] if args.user_test_only else CASES):
        if only and not any(case["id"].startswith(o) for o in only):
            continue
        truth = build_case(case, EVAL / "cases" / case["id"])
        print(f"{case['id']:32s} {truth.get('duration_s', '-'):>7} s  {truth['format']}")
    if args.user_test_only or (not args.no_user_test and not only):
        ut = EVAL / "user_test"
        truth = build_case(USER_TEST_CASE, ut / "demo")
        print(f"user_test_demo {truth['duration_s']} s -> {ut / 'demo' / 'interview.mp4'}")


if __name__ == "__main__":
    main()

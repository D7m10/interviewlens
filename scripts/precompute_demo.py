"""Run the full pipeline on a recording and save it as the demo report.

    python scripts/precompute_demo.py path/to/interview.mp4 --questions demo/questions_example.json

``--questions`` is a JSON file with the job info and the company's questions
(see demo/questions_example.json). Without it, questions are detected automatically.

Writes backend/demo_data/demo_report.json and copies the media next to it as
demo_media.<ext> (both git-ignored), so the "Open demo report" button loads instantly
during a live presentation. Use the backend virtualenv's Python.
"""
from __future__ import annotations

import argparse
import json
import logging
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import get_settings  # noqa: E402
from app.interviews import InterviewIn  # noqa: E402
from app.pipeline.runner import run_file  # noqa: E402
from app.storage import write_json  # noqa: E402


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video", type=Path)
    ap.add_argument("--questions", type=Path, help="JSON with job_title, candidate_label, language, questions[]")
    args = ap.parse_args()
    src = args.video.expanduser().resolve()
    if not src.exists():
        sys.exit(f"File not found: {src}")
    interview = None
    if args.questions:
        data = json.loads(args.questions.read_text(encoding="utf-8"))
        data.setdefault("consent", True)
        interview = InterviewIn.model_validate(data)
    t0 = time.time()
    report = run_file(src, interview)
    demo_dir = get_settings().demo_dir
    demo_dir.mkdir(parents=True, exist_ok=True)
    for old in demo_dir.glob("demo_media.*"):
        old.unlink()
    shutil.copy2(src, demo_dir / f"demo_media{src.suffix.lower()}")
    report["media_url"] = "/api/demo/media"
    write_json(demo_dir / "demo_report.json", report)
    found = sum(1 for e in report.get("entered_questions", []) if e["status"] == "detected")
    print(f"Demo report saved: {len(report['questions'])} questions located "
          f"({found}/{len(report.get('entered_questions', []))} entered), {len(report['observations'])} observations, "
          f"in {time.time() - t0:.0f} s -> {demo_dir / 'demo_report.json'}")


if __name__ == "__main__":
    main()

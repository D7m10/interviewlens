"""Run the full pipeline on a recording and save it as the demo report.

    python scripts/precompute_demo.py path/to/interview.mp4

Writes backend/demo_data/demo_report.json and copies the media next to it as
demo_media.<ext> (git-ignored), so the "Open demo report" button loads instantly
during a live presentation. Use the backend virtualenv's Python.
"""
from __future__ import annotations

import logging
import shutil
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.config import get_settings  # noqa: E402
from app.pipeline.runner import run_file  # noqa: E402
from app.storage import write_json  # noqa: E402


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    src = Path(sys.argv[1]).expanduser().resolve()
    if not src.exists():
        sys.exit(f"File not found: {src}")
    t0 = time.time()
    report = run_file(src)
    demo_dir = get_settings().demo_dir
    demo_dir.mkdir(parents=True, exist_ok=True)
    for old in demo_dir.glob("demo_media.*"):
        old.unlink()
    shutil.copy2(src, demo_dir / f"demo_media{src.suffix.lower()}")
    report["media_url"] = "/api/demo/media"
    write_json(demo_dir / "demo_report.json", report)
    print(f"Demo report saved ({len(report['questions'])} questions, {len(report['observations'])} observations) "
          f"in {time.time() - t0:.0f} s -> {demo_dir / 'demo_report.json'}")


if __name__ == "__main__":
    main()

"""How well does 'needs review' point at the wrong question matches? (reads the jobs of the last eval run)

    backend\\.venv\\Scripts\\python.exe eval\\review_flags.py eval\\results\\<run>

For every entered question that was asked: was it located correctly (±3 s), and was it flagged needs_review?
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

EVAL = Path(__file__).resolve().parent
run = Path(sys.argv[1])
rows = {"correct_confirmed": 0, "correct_review": 0, "wrong_confirmed": 0, "wrong_review": 0, "not_detected": 0}
details = []
for f in sorted((run / "outputs").glob("*.json")):
    out = json.loads(f.read_text(encoding="utf-8"))
    mode = "offline" if "offline" in out else "llm"
    job = out[mode]["job_id"]
    rep_path = EVAL / ".work" / "data" / "jobs" / job / "report.json"
    truth = json.loads((EVAL / "cases" / f.stem / "truth.json").read_text(encoding="utf-8"))
    if not rep_path.exists() or truth.get("expect_error"):
        continue
    rep = json.loads(rep_path.read_text(encoding="utf-8"))
    log = {r["question_id"]: r for r in rep.get("match_log", [])}
    for tq in truth["questions"]:
        r = log.get(tq["id"])
        if not tq.get("asked"):
            continue
        if not r or r["status"] == "not_detected":
            rows["not_detected"] += 1
            continue
        ok = abs((r["q_start"] or 0) - tq["start_s"]) <= 3.0
        review = r["status"] == "needs_review"
        key = f"{'correct' if ok else 'wrong'}_{'review' if review else 'confirmed'}"
        rows[key] += 1
        if not ok or review:
            details.append(f"{f.stem} {tq['id']}: {'correct' if ok else 'WRONG'} place, status {r['status']}, "
                           f"certainty {r['confidence']}, margin {r['margin']}")
print(json.dumps(rows, indent=1))
print("\n".join(details))

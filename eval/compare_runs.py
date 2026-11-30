"""Print a before/after criterion table for two evaluation result folders (used for results/before_after.md).

    backend\\.venv\\Scripts\\python.exe eval\\compare_runs.py eval\\results\\<before> eval\\results\\<after>
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def load(d: Path) -> dict:
    return json.loads((d / "metrics.json").read_text(encoding="utf-8"))


def table(before: dict, after: dict) -> str:
    rows = ["| Mode | Criterion | Before | After |", "|---|---|---|---|"]
    keys = list(before["criteria"])
    for k in keys:
        b, a = before["criteria"][k], after["criteria"].get(k, {})
        rows.append(f"| {k.split(':')[0]} | {k.split(':')[1]} | {b['passed']}/{b['applicable']} | "
                    f"{a.get('passed', '–')}/{a.get('applicable', '–')} |")
    for m in before["full_success"]:
        rows.append(f"| {m} | full success | {len(before['full_success'][m])} | {len(after['full_success'].get(m, []))} |")
    for m in before.get("stability", {}):
        b, a = before["stability"][m], after.get("stability", {}).get(m, {})
        rows.append(f"| {m} | stability (identical labels) | {b['identical']}/{b['total']} | {a.get('identical', '–')}/{a.get('total', '–')} |")
    return "\n".join(rows)


if __name__ == "__main__":
    print(table(load(Path(sys.argv[1])), load(Path(sys.argv[2]))))

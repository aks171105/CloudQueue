"""Match client start times with post-write events in the same local Docker session."""

import json
import math
import statistics
from datetime import datetime
from pathlib import Path

root = Path("benchmarks/raw")
ends = {}
for raw in (root / "processed.jsonl").read_text(encoding="utf-8-sig").splitlines():
    event = json.loads(raw)
    ends[event["order_id"]] = datetime.fromisoformat(event["timestamp"]).timestamp()
for report in sorted(root.glob("*.final.json")):
    ids = Path(str(report).replace(".final.json", ".ids"))
    rows = [row.split(",") for row in ids.read_text().splitlines()]
    if not all(key in ends for key, _, _ in rows):
        continue
    times = sorted(1000 * (ends[key] - float(start)) for key, start, _ in rows)
    duration = max(ends[key] for key, _, _ in rows) - min(
        float(start) for _, start, _ in rows
    )
    print(
        ids.stem,
        len(times),
        *[
            round(x, 2)
            for x in (
                statistics.median(times),
                times[math.ceil(0.99 * len(times)) - 1],
                duration,
                len(times) / duration,
            )
        ],
    )

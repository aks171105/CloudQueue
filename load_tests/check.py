import json
import os
import statistics
import time
from datetime import datetime
from pathlib import Path

import requests

prefix = os.environ["RUN"]
rows = [line.split(",") for line in Path(prefix + ".ids").read_text().splitlines()]
latencies = []
ends = []
deadline = time.time() + 60
for key, start, accepted in rows:
    while time.time() < deadline:
        result = requests.get("http://127.0.0.1:8080/orders/" + key, timeout=4)
        if result.status_code == 200:
            item = result.json()
            assert item["order_id"] == key and item["total_amount"] == "998.00"
            end = datetime.fromisoformat(item["processed_at"]).timestamp()
            ends.append(end)
            latencies.append(
                end - datetime.fromisoformat(item["submitted_at"]).timestamp()
            )
            break
        time.sleep(0.1)
data = dict(
    accepted=len(rows),
    persisted=len(ends),
    median_to_write_start_ms=1000 * statistics.median(latencies),
    last_write_start_s=max(ends) - float(rows[0][1]),
    verified_elapsed_s=time.time() - float(rows[0][1]),
)
print(data)
Path(prefix + ".json").write_text(json.dumps(data, indent=2))
assert len(ends) == len(rows)

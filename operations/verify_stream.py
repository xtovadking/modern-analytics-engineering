import csv
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

root = Path(sys.argv[1])

def utc_window(value):
    stamp = datetime.fromisoformat(value)
    if (stamp.utcoffset() not in (None, timedelta(0))
            or stamp.microsecond != 0):
        raise ValueError("Expected exact UTC laboratory timestamp")
    return stamp.strftime("%Y-%m-%d %H:%M:%S")
with (root / "stream_windows.csv").open(newline="") as source:
    rows = list(csv.DictReader(source))
actual = [(utc_window(r["window_start"]),
           utc_window(r["window_end"]),
           int(r["event_count"]), int(r["completed_events"]), int(r["cancelled_events"]))
          for r in rows]
expected = [("2026-01-01 12:00:00", "2026-01-01 12:01:00",3,2,1),
            ("2026-01-01 12:01:00", "2026-01-01 12:02:00",2,1,1)]
if sorted(actual) != expected:
    raise RuntimeError("Unexpected streaming windows")
late = json.loads((root / "stream_late.json").read_text())
if (late["event_id"] != "validation-late"
        or late["event_type"] != "order.completed"
        or utc_window(late["event_ts"]) != "2026-01-01 12:00:20"):
    raise RuntimeError("Late event evidence missing")

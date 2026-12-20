import csv
import json
import sys
from decimal import Decimal
from pathlib import Path
from hashlib import sha256

root = Path(sys.argv[1])

def load(name):
    return json.loads((root / name).read_text())

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

accepted = load("accepted.json")
release = load("governance_release.json")
require(accepted["status"] == "accepted" and
        release["status"] == "governance_approved" and
        accepted["run_id"] == release["run_id"] and
        accepted["gold_evidence"] == release["snapshot_evidence"] and
        accepted["gold_sha256"] == release["gold_sha256"] and
        sha256((root / "gold.csv").read_bytes()).hexdigest()
        == accepted["gold_sha256"] and
        not (root / "quarantine.json").exists() and
        not (root / "governance_revoked.json").exists(), "Invalid release")
bi = load("bi_metrics.json")
ai = load("ai_evidence.json")
require(ai["status"] == "retrieved" and
        ai["run_id"] == accepted["run_id"] and
        ai["gold_sha256"] == accepted["gold_sha256"] and
        ai["product"] == release["product"] and
        ai["contract_version"] == release["version"] and
        ai["snapshot_id"] == str(release["snapshot_evidence"]["metrics_snapshot"]),
        "Invalid AI provenance")

def normalized(records):
    return [(str(d), int(n), Decimal(str(v))) for d, n, v in records]

expected = [("2026-01-01", 2, Decimal("45.00"))]
require(normalized(bi) == normalized(ai["records"]) == expected,
        "BI/AI reporting data mismatch")
require((root / "delivery-current.csv").read_bytes() ==
        (root / "gold.csv").read_bytes(), "Gold changed during delivery")

with (root / "features.csv").open(newline="") as source:
    rows = list(csv.DictReader(source))
actual = [(int(r["product_id"]), r["as_of_date"],
           int(r["completed_lines_7d"]), Decimal(r["completed_revenue_7d"]))
          for r in rows]
expected_features = [(1001, f"2026-01-0{i}", n, Decimal(v))
                     for i, n, v in [(2,0,0),(3,1,30),(4,1,30),(5,0,0),(6,1,30)]]
require(actual == expected_features, "Point-in-time feature mismatch")
with (root / "feature_snapshot.csv").open(newline="") as source:
    snapshots = list(csv.DictReader(source))
require(len(snapshots) == 1 and 0 < int(snapshots[0]["snapshot_id"]) < 2**63,
        "Invalid feature snapshot")
print("EMAP delivery checks passed")

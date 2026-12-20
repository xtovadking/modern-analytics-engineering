import csv
import json
import os
from decimal import Decimal
from pathlib import Path
from hashlib import sha256

root = Path(os.environ["EMAP_RUN_DIR"])
(root / "accepted.json").unlink(missing_ok=True)

def require(condition, message):
    if not condition:
        raise ValueError(message)

start = root / "run_started.json"
run_id = json.loads(start.read_text())["run_id"]
require(bool(run_id) and not (root / "quarantine.json").exists(),
        "Missing or quarantined execution")

def fresh(name):
    path = root / name
    require(path.stat().st_mtime_ns >= start.stat().st_mtime_ns,
            f"Stale evidence: {name}")
    return path

cdc = json.loads(fresh("cdc.json").read_text())
require(cdc["status"] == "passed" and cdc["rows"] == 3
        and bool(cdc["partition_watermarks"]), "CDC reconciliation failed")
require(Decimal(str(cdc["completed_revenue"])) == Decimal("45.00"),
        "CDC revenue mismatch")
require("EMAP_CDC_PUBLISH=verified" in
        fresh("cdc_publish.txt").read_text().splitlines(),
        "CDC materialization read-back missing")

required = {"reconcile_daily_sales", "product_history_integrity",
            "fixture_gold_contract"}
for directory in ("dbt-build", "dbt-test"):
    report = json.loads(fresh(f"{directory}/run_results.json").read_text())
    results = report["results"]
    require(bool(results) and all(r["status"] in {"success", "pass"}
            for r in results), "Invalid dbt results")
    passed = {r["unique_id"].split(".")[-1] for r in results
              if r["status"] == "pass"}
    require(required <= passed, "Mandatory tests missing")

with fresh("gold.csv").open(newline="") as source:
    records = list(csv.DictReader(source))
require(len(records) == 1, "Unexpected Gold cardinality")
row = records[0]
require(row["order_date"] == "2026-01-01" and
        tuple(int(row[k]) for k in ("line_count", "completed_line_count",
                                   "completed_order_count")) == (3, 2, 2)
        and Decimal(row["completed_revenue"]) == Decimal("45.00"),
        "Gold business contract mismatch")
for key in ("dimension_snapshot", "fact_snapshot", "metrics_snapshot"):
    require(0 < int(row[key]) < 2**63, f"Invalid {key}")

temporary = root / "accepted.json.tmp"
temporary.write_text(json.dumps({
    "status": "accepted", "run_id": run_id,
    "completed_revenue": "45.00", "gold_evidence": row,
    "gold_sha256": sha256(fresh("gold.csv").read_bytes()).hexdigest()
}, indent=2))
temporary.replace(root / "accepted.json")

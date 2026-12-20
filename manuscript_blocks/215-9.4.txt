import json
from hashlib import sha256
import sys
from datetime import date
from pathlib import Path
from getpass import getpass
from trino.auth import BasicAuthentication
from trino.dbapi import connect

root = Path(sys.argv[1])
start, end = map(date.fromisoformat, sys.argv[2:4])

contract = json.loads(Path(
    "governance/contracts/daily_sales.json"
).read_text())

release = json.loads(
    (root / "governance_release.json").read_text()
)

accepted = json.loads((root / "accepted.json").read_text())

if (
    accepted["status"] != "accepted"
    or release["run_id"] != accepted["run_id"]
    or release["snapshot_evidence"] != accepted["gold_evidence"]
    or release["gold_sha256"] != accepted["gold_sha256"]
    or sha256((root / "gold.csv").read_bytes()).hexdigest()
       != accepted["gold_sha256"]
    or sha256((root / "query-audit.json").read_bytes()).hexdigest()
       != release["audit_sha256"]
    or release["contract_sha256"] != sha256(
        Path("governance/contracts/daily_sales.json").read_bytes()
    ).hexdigest()
    or release["policy_sha256"] != sha256(
        Path("infra/trino/secure/rules.json").read_bytes()
    ).hexdigest()
    or release["status"] != "governance_approved"
    or release["product"] != contract["product"]
    or release["version"] != contract["version"]
    or contract["classification"] != "internal"
    or contract["dataset"] != "emap.gold.daily_sales_metrics"
    or "sales_reader" not in contract["authorized_groups"]
    or (root / "quarantine.json").exists()
    or (root / "governance_revoked.json").exists()
):
    raise PermissionError("Unapproved data product")

if not 0 <= (end - start).days <= 30:
    raise ValueError("Invalid reporting interval")

snapshot = int(release["snapshot_evidence"]["metrics_snapshot"])

with connect(
    host="localhost", port=8443, http_scheme="https",
    user="emap_ai",
    auth=BasicAuthentication("emap_ai", getpass("Password: ")),
    verify="infra/trino/secure/server.crt"
) as connection:
    cursor = connection.cursor()

    cursor.execute(f"""
        SELECT order_date, completed_order_count, completed_revenue
        FROM emap.gold.daily_sales_metrics
        FOR VERSION AS OF {snapshot}
        WHERE order_date BETWEEN ? AND ?
        ORDER BY order_date
        LIMIT 31
    """, [start, end])

    records = cursor.fetchall()

print(json.dumps({
    "product": contract["product"],
    "run_id": accepted["run_id"],
    "gold_sha256": accepted["gold_sha256"],
    "contract_version": contract["version"],
    "snapshot_id": str(snapshot),
    "revenue_definition": contract["revenue_definition"],
    "columns": ["order_date", "completed_order_count",
                "completed_revenue"],
    "status": "retrieved" if records else "no_evidence",
    "records": records
}, default=str, indent=2))

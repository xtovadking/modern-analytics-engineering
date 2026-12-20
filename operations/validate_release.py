import json
import sys
import subprocess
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
        accepted["gold_sha256"] == release["gold_sha256"],
        "Acceptance or approval mismatch")
require(not (root / "quarantine.json").exists() and
        not (root / "governance_revoked.json").exists(), "Release blocked")

for key, path in {
    "contract_sha256": Path("governance/contracts/daily_sales.json"),
    "policy_sha256": Path("infra/trino/secure/rules.json"),
    "audit_sha256": root / "query-audit.json"
}.items():
    require(sha256(path.read_bytes()).hexdigest() == release[key],
            f"Evidence changed: {path}")

require(sha256((root / "gold.csv").read_bytes()).hexdigest()
        == accepted["gold_sha256"] and
        (root / "gold.csv").read_bytes() ==
        (root / "post_restart_gold.csv").read_bytes(), "Recovery mismatch")

expected = [("2026-01-01", 2, Decimal("45.00"))]
for name in ("warehouse_delivery.json", "lakehouse_delivery.json"):
    rows = [(str(d), int(n), Decimal(str(v))) for d,n,v in load(name)]
    require(rows == expected, f"Migration evidence mismatch: {name}")

for script in ("analytics/verify_delivery.py", "operations/verify_stream.py"):
    subprocess.run([sys.executable, script, str(root)], check=True)

# Record only actual operator-verified operational results.
checks = load("operational_checks.json")
required = {"checkpoint_restore", "lakehouse_restore",
            "authorization", "freshness", "dashboard", "performance"}
require(checks["run_id"] == accepted["run_id"], "Wrong execution")
for name in required:
    entry = checks["checks"][name]
    require(entry["status"] == "passed" and entry["artifacts"],
            f"Unverified operational check: {name}")
    for artifact in entry["artifacts"]:
        path = (root / artifact["path"]).resolve()
        require(path.is_relative_to(root.resolve()) and path.stat().st_size > 0
                and path.is_file()
                and path.stat().st_mtime_ns >=
                    (root / "run_started.json").stat().st_mtime_ns
                and sha256(path.read_bytes()).hexdigest() == artifact["sha256"],
                f"Missing or changed evidence: {name}")

print("EMAP laboratory release evidence checks passed")

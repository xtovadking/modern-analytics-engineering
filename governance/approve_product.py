import json
from hashlib import sha256
import sys
from pathlib import Path
from getpass import getpass
from trino.auth import BasicAuthentication
from trino.dbapi import connect
from trino.exceptions import TrinoUserError

root = Path(sys.argv[1])
(root / "governance_release.json").unlink(missing_ok=True)

def load(path):
    return json.loads(Path(path).read_text())

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

contract = load("governance/contracts/daily_sales.json")
accepted = load(root / "accepted.json")
lineage = load(root / "lineage.json")

require(accepted["status"] == "accepted", "Unapproved execution")
require(not (root / "governance_revoked.json").exists(), "Approval revoked")
require(not (root / "quarantine.json").exists(), "Quarantined run")
require(
    sha256((root / "gold.csv").read_bytes()).hexdigest()
    == accepted["gold_sha256"] and
    (root / "gold.csv").read_bytes()
    == (root / "governance-current.csv").read_bytes(),
    "Gold snapshot evidence changed"
)

results = load(root / "dbt-test/run_results.json")["results"]
passed = {
    r["unique_id"].split(".")[-1]
    for r in results if r["status"] == "pass"
}

require(
    set(contract["mandatory_tests"]) <= passed,
    "Mandatory governance tests missing"
)

require(
    lineage["gold_evidence"] == accepted["gold_evidence"]
    and lineage["run_id"] == accepted["run_id"]
    and lineage["dbt_invocation_id"]
    == load(root / "dbt-build/manifest.json")["metadata"]["invocation_id"]
    and bool(lineage["dbt_edges"]),
    "Inconsistent lineage evidence"
)

with connect(
    host="localhost", port=8443, http_scheme="https",
    user="emap_analyst",
    auth=BasicAuthentication("emap_analyst", getpass("Password: ")),
    verify="infra/trino/secure/server.crt"
) as connection:
    cursor = connection.cursor()

    cursor.execute("""
        SELECT column_name, data_type
        FROM emap.information_schema.columns
        WHERE table_schema = 'gold'
          AND table_name = 'daily_sales_metrics'
    """)

    columns = dict(cursor.fetchall())

    for name, expected in contract["required_columns"].items():
        actual = columns.get(name, "").replace(" ", "")
        require(
            actual == expected or (expected == "decimal" and
            actual.startswith("decimal(") and actual.endswith(",2)")),
            f"Contract violation: {name}"
        )

    try:
        cursor.execute("SELECT order_id FROM emap.gold.fct_sales")
        cursor.fetchall()
    except TrinoUserError as error:
        require(error.error_name == "PERMISSION_DENIED",
                "Unexpected authorization error")
    else:
        raise RuntimeError("Unauthorized detailed access")

# Complementary probes must succeed before approval.
from urllib.request import Request, urlopen
from urllib.error import HTTPError
import base64
import ssl
ctx = ssl.create_default_context(cafile="infra/trino/secure/server.crt")
bad = base64.b64encode(b"emap_invalid:invalid-password").decode()
req = Request("https://localhost:8443/v1/statement",
              data=b"SELECT 1", headers={"Authorization": "Basic " + bad,
              "X-Trino-User": "emap_invalid"})
try:
    with urlopen(req, context=ctx, timeout=10):
        raise RuntimeError("Invalid credentials accepted")
except HTTPError as error:
    require(error.code == 401, "Unexpected authentication response")

with connect(host="localhost", port=8443, http_scheme="https",
             user="emap_steward", auth=BasicAuthentication(
                 "emap_steward", getpass("Steward password: ")),
             verify="infra/trino/secure/server.crt") as conn:
    cur = conn.cursor()
    cur.execute("SELECT order_id, order_line_id FROM emap.gold.fct_sales")
    require([tuple(r) for r in cur.fetchall()] == [(None, None)] * 3,
            "Masking/cardinality failure")

audit = root / "query-audit.json"
require(audit.is_file() and audit.stat().st_size > 0
        and audit.stat().st_mtime_ns >=
            (root / "run_started.json").stat().st_mtime_ns,
        "Current query audit capture required")
require(input("Verified current analyst/steward audit events? Type VERIFIED: ")
        == "VERIFIED", "Audit review not confirmed")

temporary = root / "governance_release.json.tmp"
temporary.write_text(json.dumps({
    "status": "governance_approved",
    "product": contract["product"],
    "version": contract["version"],
    "snapshot_evidence": accepted["gold_evidence"],
    "run_id": accepted["run_id"],
    "gold_sha256": accepted["gold_sha256"],
    "contract_sha256": sha256(
        Path("governance/contracts/daily_sales.json").read_bytes()
    ).hexdigest(),
    "policy_sha256": sha256(
        Path("infra/trino/secure/rules.json").read_bytes()
    ).hexdigest(),
    "audit_sha256": sha256(audit.read_bytes()).hexdigest()
}, indent=2))
temporary.replace(root / "governance_release.json")

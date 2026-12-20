import json
import sys
import subprocess
from decimal import Decimal
from pathlib import Path

root, candidate = Path(sys.argv[1]).resolve(), Path(sys.argv[2])
route = json.loads(candidate.read_text())
if route.get("backend") != "lakehouse" or Path(route["report"]).resolve() != root:
    raise RuntimeError("Route does not identify the validated execution")
subprocess.run([sys.executable, "operations/validate_release.py", str(root)], check=True)
def read(path):
    raw = subprocess.check_output([sys.executable, "operations/read_sales.py",
                                   str(path), "2026-01-01"], text=True)
    return [(str(d), int(n), Decimal(str(v))) for d,n,v in json.loads(raw)]
expected = [("2026-01-01", 2, Decimal("45.00"))]
if read("operations/warehouse_route.json") != expected or read(candidate) != expected:
    raise RuntimeError("Live source/target reconciliation failed")
target = Path("operations/active_route.json")
temp = target.with_suffix(".tmp")
temp.write_text(json.dumps(route, indent=2))
temp.replace(target)

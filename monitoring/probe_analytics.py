import json
from datetime import datetime, timezone
from decimal import Decimal
import os
import sys
from time import perf_counter
from trino.auth import BasicAuthentication
from trino.dbapi import connect

password = os.environ["EMAP_BI_PASSWORD"]
started = perf_counter()
correct = False
error_type = None

try:
    with connect(
        host="localhost", port=8443, http_scheme="https",
        user="emap_bi",
        auth=BasicAuthentication("emap_bi", password),
        verify="infra/trino/secure/server.crt", request_timeout=10
    ) as connection:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT SUM(completed_revenue)
            FROM emap.gold.sales_metrics_v1
            WHERE order_date = DATE '2026-01-01'
        """)
        result = cursor.fetchone()[0]
        correct = result == Decimal("45.00")

except Exception as error:
    error_type = type(error).__name__

elapsed = (perf_counter() - started) * 1000

print(json.dumps({
    "observed_at": datetime.now(timezone.utc).isoformat(),
    "latency_ms": round(elapsed, 2),
    "correct": correct,
    "within_slo": correct and elapsed <= 2000,
    "error_type": error_type
}))
sys.exit(0 if correct and elapsed <= 2000 else 1)

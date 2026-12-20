import json
import os
import sys
import subprocess
from datetime import date
from pathlib import Path

import psycopg

route = json.loads(Path(sys.argv[1]).read_text())
day = date.fromisoformat(sys.argv[2])

if route["backend"] == "warehouse":
    with psycopg.connect(
        host="127.0.0.1", port=5433, dbname="emap",
        user="emap_ingest",
        password=os.environ["EMAP_INGEST_PASSWORD"]
    ) as connection:
        rows = connection.execute("""
            SELECT order_date,
                   COUNT(DISTINCT order_id)
                       FILTER (WHERE order_status = 'COMPLETED'),
                   SUM(CASE WHEN order_status = 'COMPLETED'
                       THEN quantity * unit_price ELSE 0 END)
            FROM warehouse.fact_order_lines
            WHERE order_date = %s
            GROUP BY order_date
        """, (day,)).fetchall()

elif route["backend"] == "lakehouse":
    result = subprocess.run([
        ".venv-dbt/bin/python",
        "analytics/ai/retrieve_sales.py",
        route["report"], str(day), str(day)
    ], check=True, stdout=subprocess.PIPE, text=True)

    evidence = json.loads(result.stdout)
    if evidence["status"] != "retrieved":
        raise RuntimeError("Approved evidence unavailable")

    rows = evidence["records"]

else:
    raise ValueError("Unsupported analytics backend")

print(json.dumps(rows, default=str))

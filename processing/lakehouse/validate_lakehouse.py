import json
import sys
from decimal import Decimal
from session import create_session

spark = create_session("emap-lakehouse-validation")

try:
    required = {"bronze", "silver", "gold"}

    if "--initialize" in sys.argv:
        for namespace in sorted(required):
            spark.sql(
                f"CREATE NAMESPACE IF NOT EXISTS emap.{namespace}"
            )

    namespaces = {
        row[0] for row in spark.sql(
            "SHOW NAMESPACES IN emap"
        ).collect()
    }
    assert required.issubset(namespaces)

    result = spark.sql("""
        SELECT COUNT(*) AS row_count,
               SUM(CASE WHEN order_status = 'COMPLETED'
                   THEN quantity * unit_price ELSE 0 END) AS revenue
        FROM emap.lab.order_lines
    """).first()

    snapshot = spark.sql("""
        SELECT snapshot_id
        FROM emap.lab.order_lines.refs
        WHERE name = 'main'
    """).first()

    assert result.row_count == 3
    assert result.revenue == Decimal("45.00")

    print("EMAP_ACCEPTANCE=" + json.dumps({
        "snapshot_id": snapshot.snapshot_id,
        "row_count": result.row_count,
        "revenue": str(result.revenue),
        "namespaces": sorted(required)
    }, sort_keys=True))
finally:
    spark.stop()

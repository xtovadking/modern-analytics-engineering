import json
from decimal import Decimal
from session import create_session
from batch_io import read_postgres

spark = create_session("emap-migration-verification")

baseline = read_postgres(spark, """
    SELECT order_line_id, order_id, product_id,
           quantity, unit_price, order_status, order_date
    FROM warehouse.fact_order_lines
""", """
    order_line_id BIGINT, order_id BIGINT,
    product_id BIGINT, quantity INT,
    unit_price DECIMAL(14,2), order_status STRING,
    order_date DATE
""")

silver = spark.table("emap.silver.order_lines") \
    .select(*baseline.columns)

if (baseline.exceptAll(silver).count() or
        silver.exceptAll(baseline).count()):
    raise ValueError("Warehouse migration mismatch")

gold = spark.table("emap.gold.daily_sales")
result = gold.first()

if (gold.count() != 1
        or result.line_count != 3
        or result.completed_line_count != 2
        or result.completed_revenue != Decimal("45.00")):
    raise ValueError("Gold aggregate reconciliation failed")

print("EMAP_BATCH_ACCEPTANCE=" + json.dumps({
    "status": "passed",
    "order_lines": result.line_count,
    "completed_lines": result.completed_line_count,
    "completed_revenue": str(result.completed_revenue)
}))

spark.stop()

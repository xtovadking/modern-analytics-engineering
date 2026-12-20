from decimal import Decimal
from pyspark.sql import functions as F
from session import create_session
from batch_io import publish_snapshot

spark = create_session("emap-batch-transformation")

orders = spark.table("emap.bronze.order_lines")
products = spark.table("emap.bronze.products")

def require_empty(df, message):
    if df.limit(1).count():
        raise ValueError(message)

require_empty(
    orders.filter("""
        order_line_id IS NULL OR product_id IS NULL
        OR quantity IS NULL OR quantity <= 0
        OR unit_price IS NULL OR unit_price < 0
        OR order_date IS NULL OR order_status IS NULL
    """),
    "Invalid order records"
)

require_empty(
    orders.groupBy("order_line_id").count().filter("count > 1"),
    "Duplicate order lines"
)

require_empty(
    products.groupBy("product_id").count().filter("count > 1"),
    "Duplicate product identifiers"
)

require_empty(
    orders.join(products, "product_id", "left_anti"),
    "Missing product references"
)

silver = orders.join(products, "product_id", "inner") \
    .withColumn(
        "line_amount",
        (F.col("quantity") * F.col("unit_price"))
        .cast("decimal(26,2)")
    )

silver.createOrReplaceTempView("validated_orders")

gold = spark.sql("""
    SELECT
        order_date,
        COUNT(*) AS line_count,
        SUM(
            CASE WHEN order_status = 'COMPLETED'
                 THEN 1 ELSE 0 END
        ) AS completed_line_count,
        SUM(
            CASE WHEN order_status = 'COMPLETED'
                 THEN line_amount ELSE 0 END
        ) AS completed_revenue
    FROM validated_orders
    GROUP BY order_date
""")

result = gold.first()

if (gold.count() != 1
        or result.line_count != 3
        or result.completed_line_count != 2
        or result.completed_revenue != Decimal("45.00")):
    raise ValueError("Sales reconciliation failed")

publish_snapshot(spark, silver, "emap.silver.order_lines")
publish_snapshot(spark, gold, "emap.gold.daily_sales")

spark.stop()

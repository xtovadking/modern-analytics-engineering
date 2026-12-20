from decimal import Decimal
from pyspark.sql import functions as F
from session import create_session

spark = create_session("EMAP-Iceberg-Tables")

spark.sql("CREATE NAMESPACE IF NOT EXISTS emap.lab")

schema = """
    order_line_id BIGINT, order_id BIGINT,
    product_id BIGINT, quantity INT,
    unit_price DECIMAL(12,2), order_status STRING
"""

spark.sql(f"""
    CREATE TABLE IF NOT EXISTS emap.lab.order_lines (
        {schema}, order_date DATE
    )
    USING iceberg
    PARTITIONED BY (order_date)
    TBLPROPERTIES ('format-version'='2', 'write.format.default'='parquet')
""")

rows = (
    spark.read.option("header", True)
    .option("mode", "FAILFAST")
    .schema(schema)
    .csv("/workspace/datasets/fixtures/order_lines.csv")
    .withColumn("order_date", F.lit("2026-01-01").cast("date"))
)

assert rows.count() == rows.select("order_line_id").distinct().count()
rows.createOrReplaceTempView("incoming_orders")

columns = ", ".join(rows.columns)
values = ", ".join(f"s.{c}" for c in rows.columns)
updates = ", ".join(
    f"t.{c} = s.{c}" for c in rows.columns if c != "order_line_id"
)

spark.sql(f"""
    MERGE INTO emap.lab.order_lines t
    USING incoming_orders s
    ON t.order_line_id = s.order_line_id
    WHEN MATCHED THEN UPDATE SET {updates}
    WHEN NOT MATCHED THEN INSERT ({columns}) VALUES ({values})
""")

total = spark.sql("""
    SELECT SUM(quantity * unit_price)
    FROM emap.lab.order_lines
    WHERE order_status = 'COMPLETED'
""").first()[0]

assert total == Decimal("45.00")
spark.stop()

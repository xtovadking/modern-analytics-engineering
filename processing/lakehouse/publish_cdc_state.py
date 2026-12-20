from decimal import Decimal
from pyspark.sql import functions as F
from session import create_session
from batch_io import publish_snapshot

spark = create_session("emap-cdc-current")
schema = ("order_line_id BIGINT, order_id BIGINT, product_id BIGINT, "
          "quantity INT, unit_price STRING, order_date INT, order_status STRING")
rows = (spark.read.schema(schema).option("multiLine", True)
        .option("mode", "FAILFAST")
        .json("/workspace/datasets/staged/cdc_order_lines.json")
        .withColumn("unit_price", F.col("unit_price").cast("decimal(14,2)"))
        .withColumn("order_date", F.date_add(F.lit("1970-01-01").cast("date"), F.col("order_date"))))
if rows.filter("unit_price IS NULL OR order_date IS NULL OR order_line_id IS NULL").count():
    raise ValueError("Invalid CDC materialization")
if rows.count() != 3 or rows.select("order_line_id").distinct().count() != 3:
    raise ValueError("Unexpected controlled fixture")
total = rows.filter("order_status = 'COMPLETED'").agg(
    F.sum(F.col("quantity") * F.col("unit_price"))).first()[0]
if total != Decimal("45.00"):
    raise ValueError("CDC sink reconciliation failed")
publish_snapshot(spark, rows, "emap.silver.cdc_order_lines")
stored = spark.table("emap.silver.cdc_order_lines").select(*rows.columns)
if stored.exceptAll(rows).count() or rows.exceptAll(stored).count():
    raise ValueError("CDC sink read-back mismatch")
print("EMAP_CDC_PUBLISH=verified")
spark.stop()

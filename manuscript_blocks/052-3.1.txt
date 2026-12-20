from session import create_session
from batch_io import publish_snapshot, read_postgres

spark = create_session("emap-batch-ingestion")

schema = """
    order_line_id BIGINT, order_id BIGINT,
    product_id BIGINT, quantity INT,
    unit_price DECIMAL(14,2), order_status STRING
"""

orders = read_postgres(spark, """
    SELECT l.order_line_id, l.order_id, l.product_id,
           l.quantity, l.unit_price, o.order_status,
           o.order_date
    FROM source.order_lines l
    JOIN source.orders o ON l.order_id = o.order_id
""", schema + ", order_date DATE").cache()
fixture = spark.read.schema(schema) \
    .option("header", True) \
    .option("mode", "FAILFAST") \
    .csv("/workspace/datasets/fixtures/order_lines.csv")

reference = orders.select(*fixture.columns)

if (reference.exceptAll(fixture).count() or
        fixture.exceptAll(reference).count()):
    raise ValueError("Source reconciliation failed")

products = spark.read \
    .schema("product_id BIGINT, category STRING") \
    .option("multiLine", True) \
    .option("mode", "FAILFAST") \
    .json("/workspace/datasets/staged/products.json")

publish_snapshot(spark, orders, "emap.bronze.order_lines")
publish_snapshot(spark, products, "emap.bronze.products")

spark.stop()

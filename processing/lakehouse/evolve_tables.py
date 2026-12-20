from decimal import Decimal
from session import create_session

spark = create_session("EMAP-Iceberg-Evolution")
table = "emap.lab.order_lines"

snapshot_id = spark.sql(f"""
    SELECT snapshot_id
    FROM {table}.refs
    WHERE name = 'main'
""").first()[0]

spark.sql(f"""
    ALTER TABLE {table}
    ADD COLUMNS (source_system STRING)
""")

spark.sql(f"""
    ALTER TABLE {table}
    ALTER COLUMN unit_price TYPE DECIMAL(14,2)
""")

spark.sql(f"""
    ALTER TABLE {table}
    ADD PARTITION FIELD bucket(8, product_id) AS product_bucket
""")

spark.sql(f"""
    UPDATE {table}
    SET quantity = 4, source_system = 'workshop'
    WHERE order_line_id = 2
""")


def completed_sales(relation):
    return spark.sql(f"""
        SELECT SUM(quantity * unit_price)
        FROM {relation}
        WHERE order_status = 'COMPLETED'
    """).first()[0]


historical = completed_sales(f"{table} VERSION AS OF {snapshot_id}")
current = completed_sales(table)

assert historical == Decimal("45.00")
assert current == Decimal("50.00")

spark.sql(f"""
    UPDATE {table}
    SET quantity = 3, source_system = 'baseline_fixture'
    WHERE order_line_id = 2
""")

assert completed_sales(table) == Decimal("45.00")
spark.stop()

import csv
import os
import argparse
from decimal import Decimal
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument("--reset-fixture", action="store_true")
if not parser.parse_args().reset_fixture:
    parser.error("Explicit --reset-fixture required")

with (ROOT / "datasets/fixtures/order_lines.csv").open() as file:
    rows = list(csv.DictReader(file))

if not rows or len({r["order_line_id"] for r in rows}) != len(rows):
    raise ValueError("Empty fixture or duplicate line identifiers")

products = {
    int(row["product_id"]): f"Product {row['product_id']}"
    for row in rows
}

orders = {}
for row in rows:
    order_id = int(row["order_id"])
    status = row["order_status"]

    if orders.setdefault(order_id, status) != status:
        raise ValueError(f"Inconsistent status for order {order_id}")

with psycopg.connect(os.environ["EMAP_DSN"]) as conn:
    if (conn.info.host, conn.info.port, conn.info.dbname,
            conn.info.user) != ("127.0.0.1", 5433, "emap", "emap"):
        raise RuntimeError("Not the EMAP local laboratory database")
    with conn.cursor() as cur:
        cur.execute("SELECT pg_advisory_xact_lock(925001)")
        cur.execute("SELECT EXISTS (SELECT 1 FROM pg_replication_slots "
                    "WHERE database = current_database() AND slot_type = 'logical')")
        if cur.fetchone()[0]:
            raise RuntimeError("CDC slots exist; fixture reset refused")
        cur.execute("SELECT EXISTS (SELECT 1 FROM pg_publication)")
        if cur.fetchone()[0]:
            raise RuntimeError("Publications exist; fixture reset refused")
        cur.execute(
            (ROOT / "infra/postgres/baseline.sql").read_text()
        )

        cur.execute("""
            TRUNCATE warehouse.fact_order_lines,
                     warehouse.dim_product,
                     source.order_lines,
                     source.orders,
                     source.products
        """)

        cur.executemany(
            "INSERT INTO source.products VALUES (%s, %s)",
            list(products.items())
        )

        cur.executemany(
            "INSERT INTO source.orders VALUES (%s, %s, %s)",
            [(key, "2026-01-01", status)
             for key, status in orders.items()]
        )

        cur.executemany(
            "INSERT INTO source.order_lines VALUES (%s, %s, %s, %s, %s)",
            [
                (
                    int(row["order_line_id"]),
                    int(row["order_id"]),
                    int(row["product_id"]),
                    int(row["quantity"]),
                    Decimal(row["unit_price"])
                )
                for row in rows
            ]
        )

        cur.execute("""
            INSERT INTO warehouse.dim_product
            SELECT product_id, product_name
            FROM source.products
        """)

        cur.execute("""
            INSERT INTO warehouse.fact_order_lines
            SELECT l.order_line_id, l.order_id, l.product_id,
                   o.order_date, l.quantity, l.unit_price,
                   o.order_status
            FROM source.order_lines l
            JOIN source.orders o USING (order_id)
        """)

print("Baseline warehouse loaded.")

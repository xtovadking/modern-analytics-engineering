import csv
import os
from datetime import date
from decimal import Decimal
from pathlib import Path

import psycopg

ROOT = Path(__file__).resolve().parents[1]


def test_baseline_warehouse():
    with (ROOT / "datasets/fixtures/order_lines.csv").open() as file:
        expected = sorted(
            (
                int(row["order_line_id"]),
                int(row["order_id"]),
                int(row["product_id"]),
                date(2026, 1, 1),
                int(row["quantity"]),
                Decimal(row["unit_price"]),
                row["order_status"]
            )
            for row in csv.DictReader(file)
        )

    with psycopg.connect(os.environ["EMAP_DSN"]) as conn:
        conn.execute(
            "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY"
        )

        operational = conn.execute("""
            SELECT l.order_line_id, l.order_id, l.product_id,
                   o.order_date, l.quantity, l.unit_price,
                   o.order_status
            FROM source.order_lines l
            JOIN source.orders o USING (order_id)
            ORDER BY l.order_line_id
        """).fetchall()

        analytical = conn.execute("""
            SELECT order_line_id, order_id, product_id,
                   order_date, quantity, unit_price, order_status
            FROM warehouse.fact_order_lines
            ORDER BY order_line_id
        """).fetchall()

        completed_sales = conn.execute("""
            SELECT COUNT(*), SUM(quantity * unit_price)
            FROM warehouse.fact_order_lines
            WHERE order_status = 'COMPLETED'
        """).fetchone()

    assert operational == expected
    assert analytical == expected
    assert completed_sales == (2, Decimal("45.00"))

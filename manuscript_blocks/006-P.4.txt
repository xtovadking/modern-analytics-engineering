import csv
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_sales_contract():
    path = ROOT / "datasets/fixtures/order_lines.csv"

    with path.open(newline="", encoding="utf-8") as file:
        rows = list(csv.DictReader(file))

    assert len({row["order_line_id"] for row in rows}) == len(rows)

    total = sum(
        (
            Decimal(row["unit_price"]) * int(row["quantity"])
            for row in rows
            if row["order_status"] == "COMPLETED"
        ),
        Decimal("0.00"),
    )

    assert total == Decimal("45.00")

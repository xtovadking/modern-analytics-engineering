import json
from decimal import Decimal
from confluent_kafka import Consumer, TopicPartition, KafkaError

keys = {
    "orders": "order_id",
    "order_lines": "order_line_id",
    "products": "product_id"
}

state = {table: {} for table in keys}
watermarks = {}
snapshots = set()
transitions = []

consumer = Consumer({
    "bootstrap.servers": "127.0.0.1:9092",
    "group.id": "emap-cdc-validation",
    "enable.auto.commit": False,
    "enable.partition.eof": True
})

for table, pk in keys.items():
    topic = f"emap.cdc.source.{table}"
    metadata = consumer.list_topics(topic, timeout=10).topics[topic]

    for partition in metadata.partitions:
        tp = TopicPartition(topic, partition)
        low, high = consumer.get_watermark_offsets(tp, timeout=10)

        if low != 0:
            raise ValueError("Initial CDC history unavailable")

        watermarks[f"{topic}:{partition}"] = high
        consumer.assign([TopicPartition(topic, partition, low)])

        if low == high:
            continue

        while True:
            msg = consumer.poll(15)
            if msg is None:
                raise TimeoutError("Incomplete replay")

            if msg.error():
                if (msg.error().code() == KafkaError._PARTITION_EOF
                        and msg.offset() >= high):
                    break
                raise RuntimeError(msg.error())

            if msg.offset() >= high:
                break

            key = json.loads(msg.key())[pk]
            event = json.loads(msg.value()) if msg.value() else None

            if event is None or event["op"] == "d":
                state[table].pop(key, None)
            elif event["op"] in ("r", "c", "u"):
                row = event["after"]
                if event["op"] == "r":
                    snapshots.add(table)
                if table == "order_lines":
                    row["unit_price"] = Decimal(row["unit_price"])
                state[table][key] = row

                if table == "orders" and key == 102 and event["op"] == "u":
                    transitions.append(row["order_status"])
            else:
                raise ValueError("Unsupported CDC operation")

            if msg.offset() + 1 >= high:
                break

consumer.close()

import os
import psycopg
from psycopg.rows import dict_row

with psycopg.connect(
    host="127.0.0.1", port=5433, dbname="emap",
    user="emap_ingest",
    password=os.environ["EMAP_INGEST_PASSWORD"],
    row_factory=dict_row
) as db:
    db.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
    for table, pk in keys.items():
        query = f"SELECT * FROM source.{table}"
        if table == "orders":
            query = """
                SELECT order_id, order_status,
                order_date - DATE '1970-01-01' AS order_date
                FROM source.orders
            """

        expected = {row[pk]: row for row in db.execute(query)}

        if state[table] != expected:
            raise ValueError(f"Reconciliation failed: {table}")

revenue = sum(
    row["quantity"] * row["unit_price"]
    for row in state["order_lines"].values()
    if state["orders"][row["order_id"]]["order_status"]
    == "COMPLETED"
)

if (snapshots != set(keys) or transitions[-2:] != ["CANCELLED", "COMPLETED"]
        or revenue != Decimal("45.00")):
    raise RuntimeError("CDC replay contract failed")

from pathlib import Path
target = Path("datasets/staged/cdc_order_lines.json")
target.parent.mkdir(parents=True, exist_ok=True)
rows = [
    {**line, "order_date": state["orders"][line["order_id"]]["order_date"],
     "order_status": state["orders"][line["order_id"]]["order_status"]}
    for line in state["order_lines"].values()
]
tmp = target.with_suffix(".tmp")
tmp.write_text(json.dumps(rows, default=str))
tmp.replace(target)

print(json.dumps({
    "status": "passed",
    "completed_revenue": str(revenue),
    "partition_watermarks": watermarks,
    "rows": len(rows),
    "export": str(target)
}))

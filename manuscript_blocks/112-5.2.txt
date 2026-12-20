import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from confluent_kafka import Consumer, KafkaException

consumer = Consumer({
    "bootstrap.servers": "127.0.0.1:9092",
    "group.id": "emap-order-consumer-v1",
    "auto.offset.reset": "earliest",
    "enable.auto.commit": False
})

Path("state").mkdir(exist_ok=True)
consumer.subscribe(["emap.events.orders.v1"])

try:
    message = consumer.poll(15)

    if message is None:
        raise TimeoutError("No event received")

    if message.error():
        raise KafkaException(message.error())

    event = json.loads(message.value())
    status = event["order_status"]
    timestamp = datetime.fromisoformat(event["event_time"])
    if (type(event["schema_version"]) is not int
            or event["schema_version"] != 1
            or not isinstance(event["event_id"], str)
            or not event["event_id"].strip()
            or type(event["order_id"]) is not int
            or event["order_id"] <= 0
            or status not in {"PENDING", "COMPLETED", "CANCELLED"}
            or event["event_type"] != "order." + status.lower()
            or timestamp.utcoffset() != timedelta(0)):
        raise ValueError("Invalid order event contract")
    payload = json.dumps(event, sort_keys=True)

    with sqlite3.connect("state/order_events.sqlite") as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS events (
                event_id TEXT PRIMARY KEY,
                payload TEXT NOT NULL
            )
        """)

        db.execute("""
            INSERT INTO events VALUES (?, ?)
            ON CONFLICT(event_id) DO NOTHING
        """, (event["event_id"], payload))

        stored = db.execute(
            "SELECT payload FROM events WHERE event_id = ?",
            (event["event_id"],)
        ).fetchone()[0]

        if stored != payload:
            raise ValueError("Conflicting event identifier")

    offsets = consumer.commit(
        message=message, asynchronous=False
    )

    if any(offset.error for offset in offsets):
        raise RuntimeError("Offset commit failed")

finally:
    consumer.close()

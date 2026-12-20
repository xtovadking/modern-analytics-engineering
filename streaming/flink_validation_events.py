import sys
import json
from confluent_kafka import Producer

batches = {
    "initial": [
        ("a", "12:00:05", "COMPLETED"),
        ("a", "12:00:05", "COMPLETED"),
        ("b", "12:00:09", "CANCELLED"),
        ("c", "12:00:07", "COMPLETED"),
        ("d", "12:01:15", "COMPLETED")
    ],
    "late": [("late", "12:00:20", "COMPLETED")],
    "resume": [
        ("d", "12:01:15", "COMPLETED"),
        ("e", "12:01:18", "CANCELLED"),
        ("f", "12:02:15", "COMPLETED")
    ]
}

producer = Producer({
    "bootstrap.servers": "127.0.0.1:9092",
    "enable.idempotence": True
})

errors = []

for identifier, time, status in batches[sys.argv[1]]:
    producer.produce(
        "emap.events.orders.validation.v1",
        key="101",
        value=json.dumps({
            "event_id": f"validation-{identifier}",
            "schema_version": 1,
            "event_type": f"order.{status.lower()}",
            "event_time": f"2026-01-01T{time}Z",
            "order_id": 101,
            "order_status": status
        }),
        on_delivery=lambda error, _: errors.append(error)
        if error else None
    )

if producer.flush(15) or errors:
    raise RuntimeError("Validation publication failed")

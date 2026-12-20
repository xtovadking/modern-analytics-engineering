import json
from confluent_kafka import Producer

producer = Producer({
    "bootstrap.servers": "127.0.0.1:9092",
    "enable.idempotence": True,
    "acks": "all"
})

event = {
    "event_id": "emap-order-101-completed-v1",
    "schema_version": 1,
    "event_type": "order.completed",
    "event_time": "2026-01-01T12:00:00Z",
    "order_id": 101,
    "order_status": "COMPLETED"
}

errors = []

producer.produce(
    "emap.events.orders.v1",
    key=str(event["order_id"]),
    value=json.dumps(event),
    on_delivery=lambda error, _: errors.append(error)
    if error else None
)

if producer.flush(15) or errors:
    raise RuntimeError("Event delivery was not confirmed")

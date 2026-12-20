import base64
import json
from confluent_kafka import Producer

def quarantine(message, reason):
    producer = Producer({
        "bootstrap.servers": "127.0.0.1:9092",
        "enable.idempotence": True
    })

    record = {
        "topic": message.topic(),
        "partition": message.partition(),
        "offset": message.offset(),
        "reason": reason,
        "payload_base64": base64.b64encode(
            message.value() or b""
        ).decode()
    }

    errors = []

    producer.produce(
        "emap.events.orders.v1.dlq",
        key=f"{message.topic()}:{message.partition()}:{message.offset()}",
        value=json.dumps(record),
        on_delivery=lambda error, _: errors.append(error)
        if error else None
    )

    if producer.flush(15) or errors:
        raise RuntimeError("Dead-letter publication failed")

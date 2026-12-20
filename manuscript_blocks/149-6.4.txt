import os
from pathlib import Path

root = Path("streaming/flink")

credential = (
    os.environ["POLARIS_WRITER_ID"] + ":" +
    os.environ["POLARIS_WRITER_SECRET"]
).replace("'", "''")

print((root / "order_windows.sql").read_text().replace(
    "emap-flink-windows-v1", "emap-flink-iceberg-v1"
))

print((root / "iceberg_sink.sql").read_text().replace(
    "@POLARIS_CREDENTIAL@", credential
))

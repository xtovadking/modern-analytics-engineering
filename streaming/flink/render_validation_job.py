import os
from pathlib import Path

root = Path("streaming/flink")

restore = os.getenv("FLINK_RESTORE_PATH")
if restore:
    path = restore.replace("'", "''")
    print(f"SET 'execution.state-recovery.path' = '{path}';")

credential = (
    os.environ["POLARIS_WRITER_ID"] + ":" +
    os.environ["POLARIS_WRITER_SECRET"]
).replace("'", "''")

print((root / "order_windows_validation.sql").read_text())

print((root / "iceberg_validation_sink.sql").read_text().replace(
    "@POLARIS_CREDENTIAL@", credential
))

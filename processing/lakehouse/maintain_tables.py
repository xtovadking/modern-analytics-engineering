import sys
from datetime import datetime, timedelta, timezone
from session import create_session

spark = create_session("EMAP-Iceberg-Maintenance")

spark.sql("""
    SELECT spec_id, COUNT(*) AS file_count,
           SUM(file_size_in_bytes) AS total_bytes
    FROM emap.lab.order_lines.files
    GROUP BY spec_id
""").show()

spark.sql("""
    CALL emap.system.rewrite_data_files(
        table => 'lab.order_lines'
    )
""").show()

if "--expire-approved" in sys.argv:
    cutoff = (
        datetime.now(timezone.utc) - timedelta(days=7)
    ).strftime("%Y-%m-%d %H:%M:%S")

    spark.sql(f"""
        CALL emap.system.expire_snapshots(
            table => 'lab.order_lines',
            older_than => TIMESTAMP '{cutoff}',
            retain_last => 5
        )
    """).show()

spark.stop()

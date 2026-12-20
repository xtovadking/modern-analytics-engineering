SET 'table.local-time-zone' = 'UTC';
SET 'table.exec.source.idle-timeout' = '15 s';

CREATE TABLE order_events (
    event_id STRING,
    schema_version INT,
    event_type STRING,
    event_time STRING,
    order_id BIGINT,
    order_status STRING,
    event_ts AS CASE
        WHEN event_time LIKE '%Z'
          OR event_time LIKE '%+00:00'
        THEN CAST(
            REPLACE(
                SUBSTRING(REGEXP_REPLACE(
                    event_time, '(Z|[+]00:00)$', ''
                ), 1, 23),
                'T', ' '
            ) AS TIMESTAMP(3)
        )
    END,
    WATERMARK FOR event_ts AS
        event_ts - INTERVAL '10' SECOND
) WITH (
    'connector' = 'kafka',
    'topic' = 'emap.events.orders.validation.v1',
    'properties.bootstrap.servers' = 'kafka:29092',
    'properties.group.id' = 'emap-flink-validation-v1',
    'scan.startup.mode' = 'earliest-offset',
    'format' = 'json',
    'json.fail-on-missing-field' = 'true'
);

CREATE TEMPORARY VIEW on_time_events AS
SELECT *
FROM order_events
WHERE schema_version = 1
  AND event_id IS NOT NULL
  AND event_ts IS NOT NULL
  AND (
      CURRENT_WATERMARK(event_ts) IS NULL
      OR event_ts > CURRENT_WATERMARK(event_ts)
  );

CREATE TEMPORARY VIEW late_order_events AS
SELECT event_id, event_type, event_ts
FROM order_events
WHERE schema_version = 1
  AND event_ts <= CURRENT_WATERMARK(event_ts);

CREATE TEMPORARY VIEW unique_order_events AS
SELECT window_start, window_end, event_id, event_type
FROM (
    SELECT *,
        ROW_NUMBER() OVER (
            PARTITION BY window_start, window_end, event_id
            ORDER BY event_ts ASC
        ) AS row_num
    FROM TABLE(
        TUMBLE(
            TABLE on_time_events,
            DESCRIPTOR(event_ts),
            INTERVAL '1' MINUTE
        )
    )
)
WHERE row_num = 1;

CREATE TEMPORARY VIEW order_window_metrics AS
SELECT
    window_start,
    window_end,
    COUNT(*) AS event_count,
    COUNT(CASE WHEN event_type = 'order.completed'
          THEN 1 END) AS completed_events,
    COUNT(CASE WHEN event_type = 'order.cancelled'
          THEN 1 END) AS cancelled_events
FROM unique_order_events
GROUP BY window_start, window_end;

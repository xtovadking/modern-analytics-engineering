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
    'topic' = 'emap.events.orders.v1',
    'properties.bootstrap.servers' = 'kafka:29092',
    'properties.group.id' = 'emap-flink-preview',
    'scan.startup.mode' = 'earliest-offset',
    'format' = 'json',
    'json.fail-on-missing-field' = 'true'
);

CREATE TABLE order_preview (
    event_id STRING,
    order_id BIGINT,
    event_type STRING,
    event_ts TIMESTAMP(3)
) WITH (
    'connector' = 'print'
);

INSERT INTO order_preview
SELECT event_id, order_id, event_type, event_ts
FROM order_events
WHERE schema_version = 1;

SET 'execution.checkpointing.interval' = '10 s';
SET 'execution.checkpointing.mode' = 'EXACTLY_ONCE';

CREATE CATALOG emap WITH (
    'type' = 'iceberg',
    'catalog-type' = 'rest',
    'uri' = 'http://polaris:8181/api/catalog',
    'warehouse' = 'emap',
    'rest.auth.type' = 'oauth2',
    'credential' = '@POLARIS_CREDENTIAL@',
    'oauth2-server-uri' =
        'http://polaris:8181/api/catalog/v1/oauth/tokens',
    'scope' = 'PRINCIPAL_ROLE:ALL',
    'header.Polaris-Realm' = 'EMAP',
    'io-impl' = 'org.apache.iceberg.aws.s3.S3FileIO',
    's3.endpoint' = 'http://rustfs:9000',
    's3.path-style-access' = 'true',
    'client.region' = 'us-east-1'
);

CREATE TABLE IF NOT EXISTS emap.gold.order_event_windows_validation (
    window_start TIMESTAMP(3),
    window_end TIMESTAMP(3),
    event_count BIGINT,
    completed_events BIGINT,
    cancelled_events BIGINT,
    PRIMARY KEY (window_start, window_end) NOT ENFORCED
) WITH (
    'format-version' = '2',
    'write.upsert.enabled' = 'true'
);


CREATE TEMPORARY TABLE validation_late (
    event_id STRING,
    event_type STRING,
    event_ts TIMESTAMP(3)
) WITH (
    'connector' = 'kafka',
    'topic' = 'emap.events.orders.validation.late.v1',
    'properties.bootstrap.servers' = 'kafka:29092',
    'format' = 'json'
);

EXECUTE STATEMENT SET
BEGIN
    INSERT INTO emap.gold.order_event_windows_validation
    SELECT * FROM order_window_metrics;

    INSERT INTO validation_late
    SELECT * FROM late_order_events;
END;

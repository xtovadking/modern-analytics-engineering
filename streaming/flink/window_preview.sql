CREATE TABLE window_preview (
    window_start TIMESTAMP(3),
    window_end TIMESTAMP(3),
    event_count BIGINT,
    completed_events BIGINT,
    cancelled_events BIGINT
) WITH ('connector' = 'print');

CREATE TABLE late_preview (
    event_id STRING,
    event_type STRING,
    event_ts TIMESTAMP(3)
) WITH ('connector' = 'print');

EXECUTE STATEMENT SET
BEGIN
    INSERT INTO window_preview
    SELECT * FROM order_window_metrics;

    INSERT INTO late_preview
    SELECT * FROM late_order_events;
END;

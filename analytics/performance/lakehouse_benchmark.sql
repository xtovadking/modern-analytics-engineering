CREATE OR REPLACE TABLE emap.lab.performance_sales (
    line_id BIGINT,
    order_date DATE,
    line_amount DECIMAL(14, 2)
)
WITH (
    format = 'PARQUET',
    partitioning = ARRAY['order_date']
);

-- Inspect analytical query performance.
EXPLAIN (ANALYZE, BUFFERS)
SELECT product_id,
       SUM(quantity * unit_price) AS completed_sales
FROM warehouse.fact_order_lines
WHERE order_status = 'COMPLETED'
GROUP BY product_id;

-- Validate the reference business metric.
SELECT COUNT(*) AS completed_lines,
       SUM(quantity * unit_price) AS completed_sales,
       SUM(quantity * unit_price) = 45.00 AS metric_valid
FROM warehouse.fact_order_lines
WHERE order_status = 'COMPLETED';

-- Reconcile operational and warehouse records.
WITH operational AS (
    SELECT l.order_line_id, l.order_id, l.product_id,
           o.order_date, l.quantity, l.unit_price,
           o.order_status
    FROM source.order_lines l
    JOIN source.orders o USING (order_id)
),
analytical AS (
    SELECT order_line_id, order_id, product_id,
           order_date, quantity, unit_price, order_status
    FROM warehouse.fact_order_lines
),
differences AS (
    (SELECT * FROM operational
     EXCEPT ALL
     SELECT * FROM analytical)

    UNION ALL

    (SELECT * FROM analytical
     EXCEPT ALL
     SELECT * FROM operational)
)
SELECT COUNT(*) AS mismatched_records
FROM differences;

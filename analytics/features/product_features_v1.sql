CREATE OR REPLACE TABLE emap.lab.product_features_v1 AS
WITH history (
    line_id, product_id, order_date, effective_date,
    available_date, revision, status, line_amount
) AS (
    VALUES
    (1, 1001, DATE '2026-01-01', DATE '2026-01-01',
     DATE '2026-01-02', 1, 'COMPLETED', DECIMAL '30.00'),

    (1, 1001, DATE '2026-01-01', DATE '2026-01-03',
     DATE '2026-01-04', 2, 'CANCELLED', DECIMAL '30.00'),

    (1, 1001, DATE '2026-01-01', DATE '2026-01-05',
     DATE '2026-01-05', 3, 'COMPLETED', DECIMAL '30.00')
),
observations AS (
    SELECT 1001 AS product_id, cutoff AS as_of_date
    FROM UNNEST(
        SEQUENCE(DATE '2026-01-02', DATE '2026-01-06',
                 INTERVAL '1' DAY)
    ) AS t(cutoff)
),
ranked AS (
    SELECT o.product_id, o.as_of_date, h.line_id,
           h.status, h.line_amount,
           ROW_NUMBER() OVER (
               PARTITION BY o.product_id, o.as_of_date, h.line_id
               ORDER BY h.effective_date DESC, h.revision DESC
           ) AS rn
    FROM observations o
    LEFT JOIN history h
      ON o.product_id = h.product_id
     AND h.order_date >= o.as_of_date - INTERVAL '7' DAY
     AND h.order_date < o.as_of_date
     AND h.effective_date < o.as_of_date
     AND h.available_date < o.as_of_date
)
SELECT product_id, as_of_date,
       COUNT_IF(status = 'COMPLETED') AS completed_lines_7d,
       COALESCE(
           SUM(line_amount) FILTER (WHERE status = 'COMPLETED'),
           DECIMAL '0.00'
       ) AS completed_revenue_7d
FROM ranked
WHERE rn = 1
GROUP BY product_id, as_of_date;

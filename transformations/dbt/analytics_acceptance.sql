SELECT
    m.*,
    d.snapshot_id AS dimension_snapshot,
    f.snapshot_id AS fact_snapshot,
    g.snapshot_id AS metrics_snapshot
FROM emap.gold.daily_sales_metrics m
CROSS JOIN emap.gold."dim_product$refs" d
CROSS JOIN emap.gold."fct_sales$refs" f
CROSS JOIN emap.gold."daily_sales_metrics$refs" g
WHERE d.name = 'main'
  AND f.name = 'main'
  AND g.name = 'main';

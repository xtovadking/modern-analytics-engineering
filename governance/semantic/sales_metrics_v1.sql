CREATE OR REPLACE VIEW emap.gold.sales_metrics_v1
SECURITY INVOKER
AS
SELECT
    order_date,
    line_count,
    completed_line_count,
    completed_order_count,
    completed_revenue
FROM emap.gold.daily_sales_metrics;

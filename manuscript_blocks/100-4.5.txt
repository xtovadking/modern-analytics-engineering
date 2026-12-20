{{ config(tags=['fixture']) }}

SELECT COUNT(*) AS reporting_days
FROM {{ ref('daily_sales_metrics') }}
HAVING COUNT(*) <> 1
    OR COUNT_IF(
        order_date = DATE '2026-01-01'
        AND line_count = 3
        AND completed_line_count = 2
        AND completed_order_count = 2
        AND completed_revenue = DECIMAL '45.00'
    ) <> 1

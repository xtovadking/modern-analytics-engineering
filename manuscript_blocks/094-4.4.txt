WITH actual AS (
    SELECT *
    FROM {{ ref('daily_sales_metrics') }}
),

expected AS (
    SELECT *
    FROM {{ source('baseline_gold', 'daily_sales') }}
)

SELECT
    a.order_date AS actual_date,
    e.order_date AS expected_date,
    a.completed_revenue AS actual_revenue,
    e.completed_revenue AS expected_revenue
FROM actual a
FULL OUTER JOIN expected e
    ON a.order_date = e.order_date
WHERE a.order_date IS NULL
   OR e.order_date IS NULL
   OR a.line_count IS DISTINCT FROM e.line_count
   OR a.completed_line_count
       IS DISTINCT FROM e.completed_line_count
   OR a.completed_revenue
       IS DISTINCT FROM e.completed_revenue

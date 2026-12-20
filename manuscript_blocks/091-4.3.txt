SELECT
    order_date,
    COUNT(*) AS line_count,
    COUNT_IF(order_status = 'COMPLETED')
        AS completed_line_count,
    COUNT(DISTINCT order_id) FILTER (
        WHERE order_status = 'COMPLETED'
    ) AS completed_order_count,
    SUM(recognized_revenue) AS completed_revenue
FROM {{ ref('fct_sales') }}
GROUP BY order_date

SELECT
    o.*,
    d.valid_from AS product_valid_from,
    d.category,
    CASE
        WHEN o.order_status = 'COMPLETED'
        THEN o.line_amount
        ELSE DECIMAL '0.00'
    END AS recognized_revenue
FROM {{ ref('stg_order_lines') }} o
LEFT JOIN {{ ref('dim_product') }} d
    ON o.product_id = d.product_id
   AND o.order_date >= d.valid_from
   AND (
       d.valid_to IS NULL
       OR o.order_date < d.valid_to
   )

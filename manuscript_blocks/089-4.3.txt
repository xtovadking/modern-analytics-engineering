SELECT
    order_line_id,
    order_id,
    product_id,
    order_date,
    order_status,
    quantity,
    unit_price,
    line_amount
FROM {{ source('emap_silver', 'order_lines') }}

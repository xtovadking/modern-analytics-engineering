SELECT
    product_id,
    category,
    valid_from,
    valid_to
FROM {{ source('emap_silver', 'dim_products') }}

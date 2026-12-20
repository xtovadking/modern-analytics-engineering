WITH history AS (
    SELECT *,
        LEAD(valid_from) OVER (
            PARTITION BY product_id
            ORDER BY valid_from
        ) AS next_version
    FROM {{ ref('dim_product') }}
)

SELECT *
FROM history
WHERE product_id IS NULL
   OR valid_from IS NULL
   OR valid_to IS DISTINCT FROM next_version
   OR (
       valid_to IS NOT NULL
       AND valid_to <= valid_from
   )

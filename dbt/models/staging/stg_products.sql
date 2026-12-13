SELECT
    product_id,
    name AS product_name,
    category,
    price AS current_price,
    created_at
FROM {{ source('raw', 'products') }}

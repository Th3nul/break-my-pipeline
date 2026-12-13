SELECT *
FROM {{ ref('stg_order_items') }}
WHERE unit_price <= 0
   OR unit_price IS NULL

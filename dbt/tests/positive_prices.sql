SELECT *
FROM {{ ref('stg_products') }}
WHERE current_price <= 0
   OR current_price IS NULL

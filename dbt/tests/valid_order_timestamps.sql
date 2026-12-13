SELECT *
FROM {{ ref('stg_orders') }}
WHERE updated_at < created_at

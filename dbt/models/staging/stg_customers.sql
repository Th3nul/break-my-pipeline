SELECT
    customer_id,
    full_name,
    email,
    country,
    created_at
FROM {{ source('raw', 'customers') }}

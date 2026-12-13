WITH ranked_orders AS (
    SELECT
        order_id,
        customer_id,
        status,
        created_at,
        updated_at,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY updated_at DESC
        ) AS version_rank
    FROM {{ source('raw', 'orders') }}
)

SELECT
    order_id,
    customer_id,
    status,
    created_at,
    updated_at
FROM ranked_orders
WHERE version_rank = 1

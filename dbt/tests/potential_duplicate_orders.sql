{{ config(severity='warn') }}

SELECT
    customer_id,
    status,
    created_at,
    COUNT(*) AS duplicate_count
FROM {{ ref('stg_orders') }}
GROUP BY customer_id, status, created_at
HAVING COUNT(*) > 1

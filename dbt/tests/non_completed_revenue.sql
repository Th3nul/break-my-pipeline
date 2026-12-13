SELECT *
FROM {{ ref('fct_sales') }}
WHERE status <> 'completed'
  AND net_revenue <> 0

WITH totals AS (
    SELECT
        (SELECT COALESCE(SUM(net_revenue), 0)
         FROM {{ ref('daily_sales') }}) AS daily_revenue,
        (SELECT COALESCE(SUM(net_revenue), 0)
         FROM {{ ref('fct_sales') }}) AS fact_revenue
)
SELECT *
FROM totals
WHERE daily_revenue <> fact_revenue

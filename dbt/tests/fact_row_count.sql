WITH counts AS (
    SELECT
        (SELECT COUNT(*)
         FROM {{ ref('fct_sales') }}) AS fact_count,
        (SELECT COUNT(*)
         FROM {{ ref('stg_order_items') }}) AS source_count
)
SELECT *
FROM counts
WHERE fact_count <> source_count

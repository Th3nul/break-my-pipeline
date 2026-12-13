SELECT *
FROM {{ ref('fct_sales') }}
WHERE gross_amount IS DISTINCT FROM quantity * unit_price

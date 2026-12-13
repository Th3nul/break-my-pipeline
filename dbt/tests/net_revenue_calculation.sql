SELECT *
FROM {{ ref('fct_sales') }}
WHERE net_revenue IS DISTINCT FROM
    CASE
        WHEN status = 'completed'
            THEN quantity * unit_price
        ELSE 0
    END

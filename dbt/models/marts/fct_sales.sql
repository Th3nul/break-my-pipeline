SELECT
    i.order_item_id,
    i.order_id,
    o.customer_id,
    i.product_id,
    CAST(o.created_at AS DATE) AS order_date,
    o.status,
    i.quantity,
    i.unit_price,
    CAST(
        i.quantity * i.unit_price
        AS NUMERIC(16, 2)
    ) AS gross_amount,
    CAST(
        CASE
            WHEN o.status = 'completed'
                THEN i.quantity * i.unit_price
            ELSE 0
        END
        AS NUMERIC(16, 2)
    ) AS net_revenue
FROM {{ ref('stg_order_items') }} i
LEFT JOIN {{ ref('stg_orders') }} o
    ON i.order_id = o.order_id

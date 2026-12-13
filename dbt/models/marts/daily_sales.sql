SELECT
    order_date,
    COUNT(DISTINCT order_id) AS total_orders,
    COUNT(DISTINCT CASE
        WHEN status = 'completed' THEN order_id
    END) AS completed_orders,
    COUNT(*) AS total_order_items,
    SUM(quantity) AS total_units,
    SUM(gross_amount) AS gross_amount,
    SUM(net_revenue) AS net_revenue
FROM {{ ref('fct_sales') }}
GROUP BY order_date

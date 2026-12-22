SELECT
    d.full_date AS order_date,
    COUNT(DISTINCT f.order_id)
        FILTER (WHERE f.status = 'refunded')
        AS refunded_orders,
    COUNT(DISTINCT f.order_id)
        FILTER (WHERE f.status = 'cancelled')
        AS cancelled_orders
FROM mart.fact_sales f
JOIN mart.dim_date d
    ON f.date_key = d.date_key
GROUP BY d.full_date
ORDER BY d.full_date;

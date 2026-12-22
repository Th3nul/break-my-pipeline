SELECT ROUND(
    100.0 *
    COUNT(DISTINCT order_id)
        FILTER (WHERE status = 'refunded')
    / NULLIF(COUNT(DISTINCT order_id), 0),
    2
) AS refund_rate
FROM mart.fact_sales;

SELECT ROUND(
    SUM(net_revenue) /
    NULLIF(COUNT(DISTINCT order_id), 0),
    2
) AS average_order_value
FROM mart.fact_sales
WHERE status = 'completed';

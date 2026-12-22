SELECT
    status,
    COUNT(DISTINCT order_id) AS order_count
FROM mart.fact_sales
GROUP BY status
ORDER BY order_count DESC;

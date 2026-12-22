SELECT COUNT(DISTINCT order_id) AS completed_orders
FROM mart.fact_sales
WHERE status = 'completed';

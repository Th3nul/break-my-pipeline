SELECT
    p.product_name,
    ROUND(SUM(f.net_revenue), 2) AS revenue
FROM mart.fact_sales f
JOIN mart.dim_product p
    ON f.product_id = p.product_id
WHERE f.status = 'completed'
GROUP BY p.product_id, p.product_name
ORDER BY revenue DESC
LIMIT 10;

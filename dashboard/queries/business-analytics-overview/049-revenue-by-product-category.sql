SELECT
    p.category,
    ROUND(SUM(f.net_revenue), 2) AS revenue
FROM mart.fact_sales f
JOIN mart.dim_product p
    ON f.product_id = p.product_id
GROUP BY p.category
ORDER BY revenue DESC;

WITH order_totals AS (
    SELECT o.order_id,
           o.customer_id,
           o.created_at::date AS order_date,
           SUM(oi.quantity * oi.unit_price) AS order_total
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.status = 'completed'
    GROUP BY o.order_id, o.customer_id, o.created_at::date
)
SELECT c.customer_id,
       c.full_name,
       COUNT(*) AS orders,
       SUM(ot.order_total) AS revenue,
       ROUND(AVG(ot.order_total), 2) AS avg_order_value
FROM order_totals ot
JOIN customers c ON c.customer_id = ot.customer_id
GROUP BY c.customer_id, c.full_name
ORDER BY revenue DESC;

WITH order_totals AS (
    SELECT o.order_id, o.customer_id,
           SUM(oi.quantity * oi.unit_price) AS order_total
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    WHERE o.status = 'completed'
    GROUP BY o.order_id, o.customer_id
),
customer_revenue AS (
    SELECT customer_id, SUM(order_total) AS revenue
    FROM order_totals
    GROUP BY customer_id
)
SELECT c.full_name, cr.revenue
FROM customer_revenue cr
JOIN customers c ON c.customer_id = cr.customer_id
WHERE cr.revenue > (SELECT AVG(revenue) FROM customer_revenue)
ORDER BY cr.revenue DESC;
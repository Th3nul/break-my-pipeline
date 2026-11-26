BEGIN;

INSERT INTO orders (customer_id, status, created_at, updated_at)
SELECT customer_id, status, created_at, updated_at
FROM orders
WHERE order_id = 2;

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT currval('orders_order_id_seq'), product_id, quantity, unit_price
FROM order_items
WHERE order_id = 2;

WITH order_totals AS (
    SELECT o.order_id, o.customer_id,
           o.created_at::date AS order_date,
           SUM(oi.quantity * oi.unit_price) AS order_total
    FROM orders o
    JOIN order_items oi ON oi.order_id = o.order_id
    GROUP BY o.order_id, o.customer_id, o.created_at::date
)
SELECT customer_id, order_date, order_total, COUNT(*) AS copies
FROM order_totals
GROUP BY customer_id, order_date, order_total
HAVING COUNT(*) > 1;

ROLLBACK;
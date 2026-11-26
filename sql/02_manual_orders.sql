INSERT INTO orders (customer_id, status, created_at, updated_at) VALUES
(1, 'completed', now() - interval '9 days', now() - interval '9 days'),
(2, 'completed', now() - interval '8 days', now() - interval '8 days'),
(3, 'completed', now() - interval '7 days', now() - interval '7 days'),
(1, 'completed', now() - interval '6 days', now() - interval '6 days'),
(4, 'refunded',  now() - interval '5 days', now() - interval '5 days'),
(5, 'completed', now() - interval '4 days', now() - interval '4 days'),
(2, 'completed', now() - interval '3 days', now() - interval '3 days'),
(6, 'cancelled', now() - interval '2 days', now() - interval '2 days'),
(7, 'completed', now() - interval '1 days', now() - interval '1 days'),
(1, 'completed', now(),                     now());

INSERT INTO order_items (order_id, product_id, quantity, unit_price)
SELECT v.order_id, v.product_id, v.quantity, p.price
FROM (VALUES
    (1,5,2),(1,12,1),(2,7,1),(3,5,1),(3,20,3),
    (4,33,1),(5,12,2),(6,7,1),(6,41,1),(7,5,1),
    (8,20,2),(9,33,1),(9,12,1),(10,41,2)
) AS v(order_id, product_id, quantity)
JOIN products p ON p.product_id = v.product_id;
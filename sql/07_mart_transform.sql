-- Transaction controlled by the caller.

TRUNCATE TABLE
    mart.fact_sales,
    mart.dim_customer,
    mart.dim_product,
    mart.dim_date,
    mart.dim_status;

INSERT INTO mart.dim_customer (
    customer_id,
    full_name,
    country
)
SELECT
    customer_id,
    full_name,
    country
FROM raw.customers;

INSERT INTO mart.dim_product (
    product_id,
    product_name,
    category,
    current_price
)
SELECT
    product_id,
    name,
    category,
    price
FROM raw.products;

INSERT INTO mart.dim_date (
    date_key,
    full_date,
    year,
    quarter,
    month,
    month_name,
    day,
    day_name,
    is_weekend
)
SELECT
    TO_CHAR(d, 'YYYYMMDD')::INTEGER,
    d::DATE,
    EXTRACT(YEAR FROM d)::INTEGER,
    EXTRACT(QUARTER FROM d)::INTEGER,
    EXTRACT(MONTH FROM d)::INTEGER,
    TO_CHAR(d, 'FMMonth'),
    EXTRACT(DAY FROM d)::INTEGER,
    TO_CHAR(d, 'FMDay'),
    EXTRACT(ISODOW FROM d) IN (6, 7)
FROM generate_series(
    (SELECT MIN(created_at)::DATE
     FROM mart.latest_orders)::TIMESTAMP,
    (SELECT MAX(created_at)::DATE
     FROM mart.latest_orders)::TIMESTAMP,
    INTERVAL '1 day'
) AS dates(d);

INSERT INTO mart.dim_status (
    status,
    is_revenue_eligible
)
VALUES
    ('placed', FALSE),
    ('completed', TRUE),
    ('cancelled', FALSE),
    ('refunded', FALSE);

INSERT INTO mart.fact_sales (
    order_item_id,
    order_id,
    customer_id,
    product_id,
    date_key,
    status,
    quantity,
    unit_price,
    gross_amount,
    net_revenue
)
SELECT
    i.order_item_id,
    o.order_id,
    o.customer_id,
    i.product_id,
    TO_CHAR(o.created_at, 'YYYYMMDD')::INTEGER,
    o.status,
    i.quantity,
    i.unit_price,
    i.quantity * i.unit_price,
    CASE
        WHEN s.is_revenue_eligible
        THEN i.quantity * i.unit_price
        ELSE 0
    END
FROM raw.order_items i
LEFT JOIN mart.latest_orders o
    ON i.order_id = o.order_id
LEFT JOIN mart.dim_status s
    ON o.status = s.status;

-- Prevent incomplete fact-table loads.
DO $$
BEGIN
    IF (SELECT COUNT(*) FROM mart.fact_sales)
       <> (SELECT COUNT(*) FROM raw.order_items)
    THEN
        RAISE EXCEPTION 'Fact sales row count mismatch';
    END IF;
END;
$$;

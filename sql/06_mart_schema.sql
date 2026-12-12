BEGIN;

CREATE SCHEMA IF NOT EXISTS mart;

CREATE OR REPLACE VIEW mart.latest_orders AS
SELECT DISTINCT ON (order_id)
    order_id,
    customer_id,
    status,
    created_at,
    updated_at
FROM raw.orders
ORDER BY order_id, updated_at DESC;

CREATE TABLE IF NOT EXISTS mart.dim_customer (
    customer_id INTEGER PRIMARY KEY,
    full_name TEXT NOT NULL,
    country TEXT
);

CREATE TABLE IF NOT EXISTS mart.dim_product (
    product_id INTEGER PRIMARY KEY,
    product_name TEXT NOT NULL,
    category TEXT NOT NULL,
    current_price NUMERIC(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS mart.dim_date (
    date_key INTEGER PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    quarter INTEGER NOT NULL,
    month INTEGER NOT NULL,
    month_name TEXT NOT NULL,
    day INTEGER NOT NULL,
    day_name TEXT NOT NULL,
    is_weekend BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS mart.dim_status (
    status TEXT PRIMARY KEY,
    is_revenue_eligible BOOLEAN NOT NULL
);

CREATE TABLE IF NOT EXISTS mart.fact_sales (
    order_item_id INTEGER PRIMARY KEY,
    order_id INTEGER NOT NULL,
    customer_id INTEGER
        REFERENCES mart.dim_customer(customer_id),
    product_id INTEGER NOT NULL
        REFERENCES mart.dim_product(product_id),
    date_key INTEGER NOT NULL
        REFERENCES mart.dim_date(date_key),
    status TEXT NOT NULL
        REFERENCES mart.dim_status(status),
    quantity INTEGER NOT NULL,
    unit_price NUMERIC(10,2) NOT NULL,
    gross_amount NUMERIC(16,2) NOT NULL,
    net_revenue NUMERIC(16,2) NOT NULL,
    loaded_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_fact_sales_order
ON mart.fact_sales(order_id);

CREATE INDEX IF NOT EXISTS idx_fact_sales_date
ON mart.fact_sales(date_key);

CREATE INDEX IF NOT EXISTS idx_fact_sales_product
ON mart.fact_sales(product_id);

CREATE INDEX IF NOT EXISTS idx_fact_sales_customer
ON mart.fact_sales(customer_id);

CREATE INDEX IF NOT EXISTS idx_fact_sales_status
ON mart.fact_sales(status);

COMMIT;

CHECKS = {
    "missing_customers": {
        "category": "completeness",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM mart.latest_orders
            WHERE customer_id IS NULL
        """,
    },
    "invalid_order_status": {
        "category": "validity",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM mart.latest_orders
            WHERE status IS NULL
               OR status NOT IN (
                   'placed', 'completed',
                   'cancelled', 'refunded'
               )
        """,
    },
    "negative_quantities": {
        "category": "validity",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM raw.order_items
            WHERE quantity IS NULL OR quantity <= 0
        """,
    },
    "invalid_unit_prices": {
        "category": "validity",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM raw.order_items
            WHERE unit_price IS NULL OR unit_price <= 0
        """,
    },
    "orphan_order_items": {
        "category": "integrity",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM raw.order_items i
            LEFT JOIN mart.latest_orders o
                ON i.order_id = o.order_id
            WHERE o.order_id IS NULL
        """,
    },
    "orphan_products": {
        "category": "integrity",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM raw.order_items i
            LEFT JOIN raw.products p
                ON i.product_id = p.product_id
            WHERE p.product_id IS NULL
        """,
    },
    "orphan_customers": {
        "category": "integrity",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM mart.latest_orders o
            LEFT JOIN raw.customers c
                ON o.customer_id = c.customer_id
            WHERE o.customer_id IS NOT NULL
              AND c.customer_id IS NULL
        """,
    },
    "potential_duplicate_orders": {
        "category": "uniqueness",
        "severity": "warning",
        "sql": """
            SELECT COUNT(*)
            FROM (
                SELECT customer_id, status, created_at
                FROM mart.latest_orders
                GROUP BY customer_id, status, created_at
                HAVING COUNT(*) > 1
            ) duplicates
        """,
    },
    "invalid_timestamps": {
        "category": "validity",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM mart.latest_orders
            WHERE updated_at < created_at
        """,
    },
    "fact_count_difference": {
        "category": "consistency",
        "severity": "error",
        "sql": """
            SELECT ABS(
                (SELECT COUNT(*) FROM mart.fact_sales)
                -
                (SELECT COUNT(*) FROM raw.order_items)
            )
        """,
    },
    "revenue_difference": {
        "category": "accuracy",
        "severity": "error",
        "sql": """
            SELECT ABS(
                (SELECT COALESCE(SUM(net_revenue), 0)
                 FROM mart.fact_sales)
                -
                (SELECT COALESCE(SUM(net_revenue), 0)
                 FROM analytics.fct_sales)
            )
        """,
    },
    "stale_pipeline": {
        "category": "freshness",
        "severity": "warning",
        "sql": """
            SELECT CASE
                WHEN MAX(finished_at) IS NULL THEN 1
                WHEN MAX(finished_at) <
                     clock_timestamp() - INTERVAL '2 hours'
                    THEN 1
                ELSE 0
            END
            FROM ops.pipeline_runs
            WHERE status = 'success'
        """,
    },
}


CHECKS.update({
    "daily_order_volume_anomaly": {
        "category": "anomaly",
        "severity": "warning",
        "sql": """
            WITH daily AS (
                SELECT
                    created_at::date AS order_date,
                    COUNT(*) AS orders
                FROM mart.latest_orders
                GROUP BY created_at::date
            ),
            baseline AS (
                SELECT
                    order_date,
                    orders,
                    AVG(orders) OVER (
                        ORDER BY order_date
                        ROWS BETWEEN 7 PRECEDING
                        AND 1 PRECEDING
                    ) AS average_orders,
                    STDDEV_SAMP(orders) OVER (
                        ORDER BY order_date
                        ROWS BETWEEN 7 PRECEDING
                        AND 1 PRECEDING
                    ) AS deviation,
                    COUNT(*) OVER (
                        ORDER BY order_date
                        ROWS BETWEEN 7 PRECEDING
                        AND 1 PRECEDING
                    ) AS history_days
                FROM daily
            )
            SELECT COUNT(*)
            FROM baseline
            WHERE history_days = 7
              AND ABS(orders - average_orders)
                  > 3 * deviation
        """,
    },
    "daily_revenue_anomaly": {
        "category": "anomaly",
        "severity": "warning",
        "sql": """
            WITH baseline AS (
                SELECT
                    order_date,
                    net_revenue,
                    AVG(net_revenue) OVER (
                        ORDER BY order_date
                        ROWS BETWEEN 7 PRECEDING
                        AND 1 PRECEDING
                    ) AS average_revenue,
                    STDDEV_SAMP(net_revenue) OVER (
                        ORDER BY order_date
                        ROWS BETWEEN 7 PRECEDING
                        AND 1 PRECEDING
                    ) AS deviation,
                    COUNT(*) OVER (
                        ORDER BY order_date
                        ROWS BETWEEN 7 PRECEDING
                        AND 1 PRECEDING
                    ) AS history_days
                FROM analytics.daily_sales
            )
            SELECT COUNT(*)
            FROM baseline
            WHERE history_days = 7
              AND ABS(net_revenue - average_revenue)
                  > 3 * deviation
        """,
    },
    "future_order_timestamps": {
        "category": "validity",
        "severity": "error",
        "sql": """
            SELECT COUNT(*)
            FROM mart.latest_orders
            WHERE created_at >
                (clock_timestamp() AT TIME ZONE 'UTC')
                + INTERVAL '5 minutes'
        """,
    },
    "empty_fact_table": {
        "category": "completeness",
        "severity": "error",
        "sql": """
            SELECT CASE
                WHEN COUNT(*) = 0 THEN 1
                ELSE 0
            END
            FROM mart.fact_sales
        """,
    },
})

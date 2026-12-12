import logging
from contextlib import closing

from pipeline.db import get_warehouse_connection

logger = logging.getLogger(__name__)


def run_validation():
    checks = {
        "fact_row_count": """
            SELECT
                (SELECT COUNT(*) FROM mart.fact_sales) =
                (SELECT COUNT(*) FROM raw.order_items)
        """,
        "unique_order_items": """
            SELECT COUNT(*) = COUNT(DISTINCT order_item_id)
            FROM mart.fact_sales
        """,
        "positive_quantities": """
            SELECT COUNT(*) = 0
            FROM mart.fact_sales
            WHERE quantity IS NULL OR quantity <= 0
        """,
        "gross_amount_reconciliation": """
            SELECT
                (SELECT COALESCE(SUM(gross_amount), 0)
                 FROM mart.fact_sales) =
                (SELECT COALESCE(SUM(quantity * unit_price), 0)
                 FROM raw.order_items)
        """,
        "net_revenue_reconciliation": """
            SELECT
                (SELECT COALESCE(SUM(net_revenue), 0)
                 FROM mart.fact_sales) =
                (SELECT COALESCE(SUM(i.quantity * i.unit_price), 0)
                 FROM raw.order_items i
                 JOIN mart.latest_orders o
                   ON i.order_id = o.order_id
                 WHERE o.status = 'completed')
        """,
        "non_completed_revenue": """
            SELECT COUNT(*) = 0
            FROM mart.fact_sales
            WHERE status <> 'completed'
              AND net_revenue <> 0
        """,
        "order_status_consistency": """
            SELECT COUNT(*) = 0
            FROM mart.fact_sales f
            LEFT JOIN mart.latest_orders o
              ON f.order_id = o.order_id
            WHERE o.order_id IS NULL
               OR f.status IS DISTINCT FROM o.status
        """,
    }

    failures = []

    with closing(get_warehouse_connection()) as conn:
        conn.set_session(
            readonly=True,
            isolation_level="REPEATABLE READ"
        )

        with conn.cursor() as cur:
            for name, query in checks.items():
                cur.execute(query)
                passed = cur.fetchone()[0] is True

                logger.info(
                    "%s: %s",
                    name,
                    "PASS" if passed else "FAIL"
                )

                if not passed:
                    failures.append(name)

    if failures:
        raise RuntimeError(
            "Warehouse validation failed: "
            + ", ".join(failures)
        )

    logger.info(
        "All %s warehouse validation checks passed",
        len(checks)
    )

    return {"passed": len(checks), "failed": 0}


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )
    run_validation()

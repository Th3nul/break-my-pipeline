from contextlib import closing

import pytest

from monitor.checks import CHECKS
from monitor.run import run_monitoring
from monitor.reconcile import reconcile_orders
from pipeline.db import get_warehouse_connection


def test_monitoring_rules_registered():
    assert len(CHECKS) == 16

    for name, check in CHECKS.items():
        assert name
        assert check["category"]
        assert check["severity"] in ("error", "warning")
        assert check["sql"].strip()


def test_healthy_monitoring_run():
    result = run_monitoring()

    assert result["status"] in ("success", "warning")
    assert result["fail"] == 0
    assert result["error"] == 0
    assert result["pass"] + result["warn"] == len(CHECKS)


def test_monitoring_results_persisted():
    result = run_monitoring()

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*)
                FROM ops.quality_results
                WHERE quality_run_id = %s
            """, (result["quality_run_id"],))

            assert cur.fetchone()[0] == len(CHECKS)


@pytest.mark.parametrize(
    "check_name,mutation",
    [
        (
            "negative_quantities",
            """
            UPDATE raw.order_items
            SET quantity = -1
            WHERE order_item_id = (
                SELECT MIN(order_item_id)
                FROM raw.order_items
            )
            """,
        ),
        (
            "missing_customers",
            """
            UPDATE raw.orders
            SET customer_id = NULL
            WHERE order_id = (
                SELECT MIN(order_id)
                FROM raw.orders
            )
            """,
        ),
        (
            "invalid_order_status",
            """
            UPDATE raw.orders
            SET status = 'INVALID_STATUS'
            WHERE order_id = (
                SELECT MIN(order_id)
                FROM raw.orders
            )
            """,
        ),
        (
            "invalid_unit_prices",
            """
            UPDATE raw.order_items
            SET unit_price = -10
            WHERE order_item_id = (
                SELECT MIN(order_item_id)
                FROM raw.order_items
            )
            """,
        ),
        (
            "orphan_products",
            """
            UPDATE raw.order_items
            SET product_id = -999999
            WHERE order_item_id = (
                SELECT MIN(order_item_id)
                FROM raw.order_items
            )
            """,
        ),
    ],
)
def test_fault_detection(check_name, mutation):
    with closing(get_warehouse_connection()) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(CHECKS[check_name]["sql"])
                baseline = cur.fetchone()[0]

                assert baseline == 0

                cur.execute(mutation)
                assert cur.rowcount > 0

                cur.execute(CHECKS[check_name]["sql"])
                detected = cur.fetchone()[0]

                assert detected > baseline

        finally:
            conn.rollback()


def test_source_reconciliation():
    result = reconcile_orders()

    assert result["missing"] == 0
    assert result["stale"] == 0
    assert result["late_arrivals"] == 0
    assert result["warehouse_only"] == 0


def test_quality_run_summary_consistency():
    result = run_monitoring()

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    passed_checks,
                    failed_checks,
                    warning_checks,
                    finished_at
                FROM ops.quality_runs
                WHERE quality_run_id = %s
            """, (result["quality_run_id"],))

            passed, failed, warnings, finished = cur.fetchone()

            assert passed + failed + warnings == len(CHECKS)
            assert finished is not None
            assert failed == 0

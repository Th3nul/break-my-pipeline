import logging
from contextlib import closing
from datetime import timedelta

from pipeline.db import (
    get_source_connection,
    get_warehouse_connection,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


def reconcile_orders():
    with closing(get_source_connection()) as source:
        source.set_session(
            readonly=True,
            isolation_level="REPEATABLE READ",
        )

        with source.cursor() as cur:
            cur.execute("""
                SELECT order_id, updated_at
                FROM public.orders
            """)

            source_orders = dict(cur.fetchall())

    with closing(get_warehouse_connection()) as target:
        target.set_session(
            isolation_level="REPEATABLE READ"
        )

        with target.cursor() as cur:
            cur.execute("""
                SELECT order_id, MAX(updated_at)
                FROM raw.orders
                GROUP BY order_id
            """)

            warehouse_orders = dict(cur.fetchall())

            cur.execute("""
                SELECT last_watermark
                FROM ops.watermarks
                WHERE table_name = 'orders'
            """)

            watermark = cur.fetchone()[0]

            lower_bound = watermark - timedelta(minutes=5)

            missing = set(source_orders) - set(warehouse_orders)

            stale = {
                order_id
                for order_id, updated_at in source_orders.items()
                if order_id in warehouse_orders
                and updated_at > warehouse_orders[order_id]
            }

            late_arrivals = {
                order_id
                for order_id in missing | stale
                if source_orders[order_id] < lower_bound
            }

            warehouse_only = (
                set(warehouse_orders) - set(source_orders)
            )

            checks = {
                "missing_source_orders": (
                    len(missing), "error"
                ),
                "stale_order_versions": (
                    len(stale), "error"
                ),
                "late_arriving_orders": (
                    len(late_arrivals), "error"
                ),
                "warehouse_only_orders": (
                    len(warehouse_only), "warning"
                ),
            }

            cur.execute("""
                INSERT INTO ops.quality_runs
                DEFAULT VALUES
                RETURNING quality_run_id
            """)

            run_id = cur.fetchone()[0]

            passed = failed = warnings = 0

            for name, (value, severity) in checks.items():
                if value == 0:
                    status = "pass"
                    passed += 1
                elif severity == "warning":
                    status = "warn"
                    warnings += 1
                else:
                    status = "fail"
                    failed += 1

                cur.execute("""
                    INSERT INTO ops.quality_results (
                        quality_run_id,
                        check_name,
                        category,
                        severity,
                        status,
                        observed_value,
                        expected_value,
                        message
                    )
                    VALUES (
                        %s, %s, 'reconciliation',
                        %s, %s, %s, 0, %s
                    )
                """, (
                    run_id,
                    name,
                    severity,
                    status,
                    value,
                    f"Detected records: {value}",
                ))

                logger.info(
                    "%s | %s | count=%s",
                    name,
                    status.upper(),
                    value,
                )

            run_status = (
                "failed" if failed
                else "warning" if warnings
                else "success"
            )

            cur.execute("""
                UPDATE ops.quality_runs
                SET finished_at = clock_timestamp(),
                    status = %s,
                    passed_checks = %s,
                    failed_checks = %s,
                    warning_checks = %s
                WHERE quality_run_id = %s
            """, (
                run_status,
                passed,
                failed,
                warnings,
                run_id,
            ))

        target.commit()

    result = {
        "quality_run_id": run_id,
        "status": run_status,
        "missing": len(missing),
        "stale": len(stale),
        "late_arrivals": len(late_arrivals),
        "warehouse_only": len(warehouse_only),
    }

    logger.info("Reconciliation result: %s", result)

    if failed:
        raise RuntimeError(
            f"Source reconciliation failed: {result}"
        )

    return result


if __name__ == "__main__":
    reconcile_orders()

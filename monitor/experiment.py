import argparse
from contextlib import closing

from monitor.run import run_monitoring
from monitor.reconcile import reconcile_orders
from pipeline.db import (
    get_source_connection,
    get_warehouse_connection,
)


def expect_failure(function, expected_check):
    try:
        function()
    except RuntimeError:
        pass
    else:
        raise AssertionError("Expected monitoring failure")

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT status, observed_value
                FROM ops.quality_results
                WHERE quality_run_id = (
                    SELECT MAX(quality_run_id)
                    FROM ops.quality_runs
                )
                AND check_name = %s
            """, (expected_check,))

            result = cur.fetchone()

            assert result is not None
            assert result[0] == "fail"
            assert result[1] > 0

    print(f"PASS: {expected_check} detected and recorded")


def negative_quantity_experiment():
    print("\n===== NEGATIVE QUANTITY EXPERIMENT =====")

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT order_item_id, quantity
                FROM raw.order_items
                WHERE quantity > 0
                ORDER BY order_item_id
                LIMIT 1
            """)

            item_id, original_quantity = cur.fetchone()

        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE raw.order_items
                    SET quantity = -1
                    WHERE order_item_id = %s
                """, (item_id,))

            conn.commit()

            expect_failure(
                run_monitoring,
                "negative_quantities",
            )

        finally:
            conn.rollback()

            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE raw.order_items
                    SET quantity = %s
                    WHERE order_item_id = %s
                """, (original_quantity, item_id))

            conn.commit()

    run_monitoring()
    print("PASS: Negative quantity recovery")


def late_arrival_experiment():
    print("\n===== LATE ARRIVAL EXPERIMENT =====")

    with closing(get_source_connection()) as conn:
        inserted_id = None

        try:
            with conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO public.orders (
                        order_id,
                        customer_id,
                        status,
                        created_at,
                        updated_at
                    )
                    SELECT
                        (SELECT MAX(order_id) + 1
                         FROM public.orders),
                        customer_id,
                        'completed',
                        TIMESTAMP '2000-01-01',
                        TIMESTAMP '2000-01-01'
                    FROM public.customers
                    ORDER BY customer_id
                    LIMIT 1
                    RETURNING order_id
                """)

                inserted_id = cur.fetchone()[0]

            conn.commit()

            expect_failure(
                reconcile_orders,
                "late_arriving_orders",
            )

        finally:
            conn.rollback()

            if inserted_id is not None:
                with conn.cursor() as cur:
                    cur.execute("""
                        DELETE FROM public.orders
                        WHERE order_id = %s
                    """, (inserted_id,))

                conn.commit()

    reconcile_orders()
    print("PASS: Late arrival recovery")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--confirm-local",
        action="store_true",
    )
    args = parser.parse_args()

    if not args.confirm_local:
        parser.error(
            "Experiments require --confirm-local"
        )

    negative_quantity_experiment()
    late_arrival_experiment()

    print("\nALL MONITORING EXPERIMENTS PASSED")

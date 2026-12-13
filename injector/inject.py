import argparse
import logging
from contextlib import closing

import psycopg2

from pipeline.db import (
    get_source_connection,
    get_warehouse_connection,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


SCENARIOS = {
    "duplicate_key": {
        "table": "orders",
        "description": "Attempt duplicate primary key insertion",
        "sql": """
            INSERT INTO orders (
                order_id, customer_id, status,
                created_at, updated_at
            )
            SELECT order_id, customer_id, status,
                   created_at, updated_at
            FROM orders
            ORDER BY order_id
            LIMIT 1
        """,
        "expected_error": "23505",
    },
    "duplicate_record": {
        "table": "orders",
        "description": "Duplicate order with a different identifier",
        "sql": """
            INSERT INTO orders (
                order_id, customer_id, status,
                created_at, updated_at
            )
            SELECT
                (SELECT MAX(order_id) + 1 FROM orders),
                customer_id, status,
                created_at, updated_at
            FROM orders
            ORDER BY order_id
            LIMIT 1
        """,
        "expected_error": None,
    },
    "missing_customer": {
        "table": "orders",
        "description": "Remove customer reference from an order",
        "sql": """
            UPDATE orders
            SET customer_id = NULL
            WHERE order_id = (
                SELECT MIN(order_id)
                FROM orders
                WHERE customer_id IS NOT NULL
            )
        """,
        "expected_error": None,
    },
    "negative_quantity": {
        "table": "order_items",
        "description": "Introduce an invalid negative quantity",
        "sql": """
            UPDATE order_items
            SET quantity = -1
            WHERE order_item_id = (
                SELECT MIN(order_item_id)
                FROM order_items
                WHERE quantity > 0
            )
        """,
        "expected_error": None,
    },
    "invalid_status": {
        "table": "orders",
        "description": "Introduce an unsupported order status",
        "sql": """
            UPDATE orders
            SET status = 'INVALID_STATUS'
            WHERE order_id = (
                SELECT MIN(order_id)
                FROM orders
            )
        """,
        "expected_error": None,
    },
    "late_arrival": {
        "table": "orders",
        "description": "Insert an order with an old timestamp",
        "sql": """
            INSERT INTO orders (
                order_id, customer_id, status,
                created_at, updated_at
            )
            SELECT
                (SELECT MAX(order_id) + 1 FROM orders),
                customer_id,
                'completed',
                TIMESTAMP '2000-01-01 00:00:00',
                TIMESTAMP '2000-01-01 00:00:00'
            FROM customers
            ORDER BY customer_id
            LIMIT 1
        """,
        "expected_error": None,
    },
    "schema_drift": {
        "table": "orders",
        "description": "Temporarily rename a required source column",
        "sql": """
            ALTER TABLE orders
            RENAME COLUMN updated_at TO modified_at
        """,
        "expected_error": None,
    },
}


def start_fault(fault_type, scenario):
    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO ops.fault_runs (
                    fault_type,
                    target_table,
                    description
                )
                VALUES (%s, %s, %s)
                RETURNING fault_id
            """, (
                fault_type,
                scenario["table"],
                scenario["description"],
            ))

            fault_id = cur.fetchone()[0]

        conn.commit()

    return fault_id


def finish_fault(
    fault_id,
    status,
    affected_rows,
    rolled_back,
    error_message=None,
):
    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                UPDATE ops.fault_runs
                SET status = %s,
                    affected_rows = %s,
                    rolled_back = %s,
                    error_message = %s,
                    finished_at = clock_timestamp()
                WHERE fault_id = %s
            """, (
                status,
                affected_rows,
                rolled_back,
                error_message,
                fault_id,
            ))

        conn.commit()


def inject_fault(fault_type):
    if fault_type not in SCENARIOS:
        raise ValueError(f"Unknown fault: {fault_type}")

    scenario = SCENARIOS[fault_type]
    fault_id = start_fault(fault_type, scenario)

    status = "failed"
    affected_rows = 0
    error_message = None
    rolled_back = False

    logger.info(
        "Fault %s started | type=%s",
        fault_id,
        fault_type,
    )

    try:
        with closing(get_source_connection()) as conn:
            try:
                with conn.cursor() as cur:
                    cur.execute(
                        "SET LOCAL lock_timeout = '5s'"
                    )
                    cur.execute(
                        "SET LOCAL statement_timeout = '15s'"
                    )
                    cur.execute(scenario["sql"])

                    affected_rows = max(cur.rowcount, 0)

                    if scenario["expected_error"]:
                        raise RuntimeError(
                            "Expected constraint violation did not occur"
                        )

                    if (
                        fault_type != "schema_drift"
                        and affected_rows == 0
                    ):
                        raise RuntimeError(
                            "No eligible records found"
                        )

                    status = "injected"

            except psycopg2.Error as exc:
                error_message = exc.pgcode or type(exc).__name__

                if exc.pgcode == scenario["expected_error"]:
                    status = "blocked"
                else:
                    status = "failed"

            finally:
                conn.rollback()
                rolled_back = True

    except Exception as exc:
        status = "failed"
        error_message = str(exc)

    finish_fault(
        fault_id,
        status,
        affected_rows,
        rolled_back,
        error_message,
    )

    result = {
        "fault_id": fault_id,
        "fault_type": fault_type,
        "status": status,
        "affected_rows": affected_rows,
        "rolled_back": rolled_back,
        "error": error_message,
    }

    logger.info("Fault result: %s", result)

    return result


def main():
    parser = argparse.ArgumentParser(
        description="Controlled database fault injection"
    )

    parser.add_argument(
        "--fault",
        required=True,
        choices=[*SCENARIOS, "all"],
    )

    args = parser.parse_args()

    faults = (
        list(SCENARIOS)
        if args.fault == "all"
        else [args.fault]
    )

    results = [
        inject_fault(fault)
        for fault in faults
    ]

    if any(
        result["status"] == "failed"
        for result in results
    ):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

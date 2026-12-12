from contextlib import closing
from datetime import timedelta
from unittest.mock import patch

import psycopg2
import pytest

from pipeline.db import (
    get_source_connection,
    get_warehouse_connection,
)
from pipeline.load import run_pipeline, OVERLAP


def warehouse_snapshot():
    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            result = {}

            for table in (
                "customers",
                "products",
                "orders",
                "order_items",
            ):
                cur.execute(f"""
                    SELECT COUNT(*),
                           MD5(COALESCE(
                               STRING_AGG(
                                   row_to_json(t)::text,
                                   ',' ORDER BY row_to_json(t)::text
                               ), ''
                           ))
                    FROM raw.{table} t
                """)
                result[table] = cur.fetchone()

            cur.execute("""
                SELECT last_watermark, updated_at
                FROM ops.watermarks
                WHERE table_name = 'orders'
            """)
            result["watermark"] = cur.fetchone()

            return result


def test_watermark_overlap():
    assert OVERLAP == timedelta(minutes=5)


def test_source_connection():
    with closing(get_source_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database()")
            assert cur.fetchone()[0] == "shop_app"


def test_warehouse_connection():
    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT current_database()")
            assert cur.fetchone()[0] == "warehouse"


def test_pipeline_idempotency():
    run_pipeline()

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM raw.orders")
            before = cur.fetchone()[0]

    run_pipeline()

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM raw.orders")
            after = cur.fetchone()[0]

            cur.execute("""
                SELECT COUNT(*)
                FROM (
                    SELECT order_id, updated_at
                    FROM raw.orders
                    GROUP BY order_id, updated_at
                    HAVING COUNT(*) > 1
                ) duplicates
            """)

            assert cur.fetchone()[0] == 0

    assert before == after


def test_transaction_rollback():
    before = warehouse_snapshot()

    def forced_failure(source_cur, target_cur):
        target_cur.execute("SELECT 1 / 0")

    with patch(
        "pipeline.load.load_orders",
        side_effect=forced_failure,
    ):
        with pytest.raises(psycopg2.errors.DivisionByZero):
            run_pipeline()

    assert warehouse_snapshot() == before


def test_pipeline_recovery():
    run_pipeline()

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT status
                FROM ops.pipeline_runs
                ORDER BY run_id DESC
                LIMIT 1
            """)

            assert cur.fetchone()[0] == "success"

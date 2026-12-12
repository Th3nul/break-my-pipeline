from contextlib import closing
from unittest.mock import patch

import pytest

from pipeline.db import get_warehouse_connection
from pipeline.transform import run_transform
from pipeline.validate import run_validation


def warehouse_snapshot():
    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*),
                       COALESCE(SUM(quantity), 0),
                       COALESCE(SUM(gross_amount), 0),
                       COALESCE(SUM(net_revenue), 0)
                FROM mart.fact_sales
            """)
            return cur.fetchone()


def test_transform_success():
    result = run_transform()

    assert result["rows"] > 0
    assert result["units"] >= result["rows"]


def test_transform_idempotency():
    run_transform()
    before = warehouse_snapshot()

    run_transform()
    after = warehouse_snapshot()

    assert before == after


def test_fact_count_matches_raw():
    run_transform()

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    (SELECT COUNT(*) FROM mart.fact_sales),
                    (SELECT COUNT(*) FROM raw.order_items)
            """)

            fact_count, raw_count = cur.fetchone()

    assert fact_count == raw_count


def test_revenue_calculation():
    run_transform()

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT COUNT(*)
                FROM mart.fact_sales
                WHERE net_revenue IS DISTINCT FROM
                    CASE
                        WHEN status = 'completed'
                        THEN quantity * unit_price
                        ELSE 0
                    END
            """)

            assert cur.fetchone()[0] == 0


def test_transform_rollback(tmp_path):
    run_transform()
    before = warehouse_snapshot()

    broken_sql = tmp_path / "broken_transform.sql"

    broken_sql.write_text("""
        DELETE FROM mart.fact_sales;
        SELECT 1 / 0;
    """)

    with patch(
        "pipeline.transform.TRANSFORM_SQL",
        broken_sql
    ):
        with pytest.raises(Exception, match="division by zero"):
            run_transform()

    assert warehouse_snapshot() == before


def test_validation_success():
    run_transform()
    result = run_validation()

    assert result["passed"] == 7
    assert result["failed"] == 0


def test_validation_detects_corruption():
    run_transform()

    try:
        with closing(get_warehouse_connection()) as conn:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE mart.fact_sales
                    SET gross_amount = gross_amount + 1
                    WHERE order_item_id = (
                        SELECT MIN(order_item_id)
                        FROM mart.fact_sales
                    )
                """)
            conn.commit()

        with pytest.raises(
            RuntimeError,
            match="gross_amount_reconciliation"
        ):
            run_validation()

    finally:
        run_transform()

    assert run_validation()["failed"] == 0

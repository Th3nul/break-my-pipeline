from contextlib import closing

import pytest

from injector.inject import SCENARIOS, inject_fault
from pipeline.db import (
    get_source_connection,
    get_warehouse_connection,
)


def source_snapshot():
    snapshot = {}

    with closing(get_source_connection()) as conn:
        with conn.cursor() as cur:
            for table in (
                "customers",
                "products",
                "orders",
                "order_items",
            ):
                cur.execute(f"""
                    SELECT
                        COUNT(*),
                        MD5(
                            COALESCE(
                                STRING_AGG(
                                    row_to_json(t)::text,
                                    '' ORDER BY row_to_json(t)::text
                                ),
                                ''
                            )
                        )
                    FROM public.{table} AS t
                """)

                snapshot[table] = cur.fetchone()

            cur.execute("""
                SELECT
                    table_name,
                    column_name,
                    data_type,
                    is_nullable
                FROM information_schema.columns
                WHERE table_schema = 'public'
                  AND table_name IN (
                      'customers',
                      'products',
                      'orders',
                      'order_items'
                  )
                ORDER BY table_name, ordinal_position
            """)

            snapshot["schema"] = cur.fetchall()

    return snapshot


@pytest.mark.parametrize(
    "fault_type",
    list(SCENARIOS),
)
def test_fault_injection_and_rollback(fault_type):
    before = source_snapshot()

    result = inject_fault(fault_type)

    after = source_snapshot()

    expected_status = (
        "blocked"
        if fault_type == "duplicate_key"
        else "injected"
    )

    assert result["status"] == expected_status
    assert result["rolled_back"] is True

    if fault_type == "duplicate_key":
        assert result["error"] == "23505"
        assert result["affected_rows"] == 0

    elif fault_type != "schema_drift":
        assert result["affected_rows"] == 1

    assert before == after


def test_fault_history():
    result = inject_fault("negative_quantity")

    with closing(get_warehouse_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT
                    fault_type,
                    status,
                    affected_rows,
                    rolled_back,
                    finished_at
                FROM ops.fault_runs
                WHERE fault_id = %s
            """, (result["fault_id"],))

            row = cur.fetchone()

    assert row is not None
    assert row[0] == "negative_quantity"
    assert row[1] == "injected"
    assert row[2] == 1
    assert row[3] is True
    assert row[4] is not None


def test_unknown_fault():
    with pytest.raises(ValueError):
        inject_fault("unknown_fault")

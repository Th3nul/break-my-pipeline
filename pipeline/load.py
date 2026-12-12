import logging
from contextlib import closing
from datetime import timedelta

from psycopg2 import sql
from psycopg2.extras import execute_values

from pipeline.db import (
    get_source_connection,
    get_warehouse_connection,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)

PIPELINE_NAME = "shop_to_warehouse"
OVERLAP = timedelta(minutes=5)
LOCK_ID = 81001

FULL_REFRESH_TABLES = {
    "customers": (
        "customer_id",
        "full_name",
        "email",
        "country",
        "created_at",
    ),
    "products": (
        "product_id",
        "name",
        "category",
        "price",
        "created_at",
    ),
    "order_items": (
        "order_item_id",
        "order_id",
        "product_id",
        "quantity",
        "unit_price",
    ),
}


def start_run(conn):
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO ops.pipeline_runs (pipeline_name)
            VALUES (%s)
            RETURNING run_id
            """,
            (PIPELINE_NAME,),
        )
        run_id = cur.fetchone()[0]

    conn.commit()
    return run_id


def finish_run(
    conn,
    run_id,
    status,
    extracted=0,
    loaded=0,
    error=None,
):
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE ops.pipeline_runs
            SET finished_at = clock_timestamp(),
                status = %s,
                rows_extracted = %s,
                rows_loaded = %s,
                error_message = %s
            WHERE run_id = %s
            """,
            (status, extracted, loaded, error, run_id),
        )


def full_refresh(source_cur, target_cur, table, columns):
    column_sql = sql.SQL(", ").join(
        sql.Identifier(column) for column in columns
    )

    source_cur.execute(
        sql.SQL("SELECT {} FROM public.{}").format(
            column_sql,
            sql.Identifier(table),
        )
    )

    rows = source_cur.fetchall()

    target_cur.execute(
        sql.SQL("TRUNCATE TABLE raw.{}").format(
            sql.Identifier(table)
        )
    )

    if rows:
        query = sql.SQL(
            "INSERT INTO raw.{} ({}) VALUES %s"
        ).format(
            sql.Identifier(table),
            column_sql,
        )

        execute_values(
            target_cur,
            query.as_string(target_cur),
            rows,
            page_size=1000,
        )

    logger.info(
        "%s | full refresh | extracted=%s | loaded=%s",
        table,
        len(rows),
        len(rows),
    )

    return len(rows), len(rows)


def load_orders(source_cur, target_cur):
    target_cur.execute(
        """
        SELECT last_watermark
        FROM ops.watermarks
        WHERE table_name = 'orders'
        FOR UPDATE
        """
    )

    watermark = target_cur.fetchone()[0]
    lower_bound = watermark - OVERLAP

    source_cur.execute(
        """
        SELECT
            order_id,
            customer_id,
            status,
            created_at,
            updated_at
        FROM public.orders
        WHERE updated_at >= %s
        ORDER BY updated_at, order_id
        """,
        (lower_bound,),
    )

    rows = source_cur.fetchall()

    if not rows:
        logger.info("orders | no new records")
        return 0, 0

    inserted = execute_values(
        target_cur,
        """
        INSERT INTO raw.orders (
            order_id,
            customer_id,
            status,
            created_at,
            updated_at
        )
        VALUES %s
        ON CONFLICT (order_id, updated_at)
        DO NOTHING
        RETURNING order_id
        """,
        rows,
        page_size=1000,
        fetch=True,
    )

    new_watermark = max(
        watermark,
        max(row[4] for row in rows),
    )

    target_cur.execute(
        """
        UPDATE ops.watermarks
        SET last_watermark = %s,
            updated_at = NOW()
        WHERE table_name = 'orders'
        """,
        (new_watermark,),
    )

    logger.info(
        "orders | incremental | extracted=%s | "
        "inserted=%s | skipped=%s",
        len(rows),
        len(inserted),
        len(rows) - len(inserted),
    )

    logger.info(
        "Watermark: %s -> %s",
        watermark,
        new_watermark,
    )

    return len(rows), len(inserted)


def run_pipeline():
    extracted = 0
    loaded = 0

    with closing(get_warehouse_connection()) as target:
        with target.cursor() as cur:
            cur.execute(
                "SELECT pg_try_advisory_lock(%s)",
                (LOCK_ID,),
            )

            if not cur.fetchone()[0]:
                raise RuntimeError(
                    "Another pipeline run is active"
                )

        run_id = start_run(target)

        logger.info("Pipeline run %s started", run_id)

        try:
            with closing(get_source_connection()) as source:
                source.set_session(
                    isolation_level="REPEATABLE READ",
                    readonly=True,
                )

                with source.cursor() as source_cur:
                    with target.cursor() as target_cur:
                        for table, columns in (
                            FULL_REFRESH_TABLES.items()
                        ):
                            e, l = full_refresh(
                                source_cur,
                                target_cur,
                                table,
                                columns,
                            )
                            extracted += e
                            loaded += l

                        e, l = load_orders(
                            source_cur,
                            target_cur,
                        )
                        extracted += e
                        loaded += l

            finish_run(
                target,
                run_id,
                "success",
                extracted,
                loaded,
            )

            target.commit()

            logger.info(
                "Pipeline run %s succeeded | "
                "extracted=%s | loaded=%s",
                run_id,
                extracted,
                loaded,
            )

        except Exception as exc:
            target.rollback()

            finish_run(
                target,
                run_id,
                "failed",
                extracted,
                0,
                type(exc).__name__,
            )

            target.commit()
            logger.exception("Pipeline run failed")
            raise


if __name__ == "__main__":
    run_pipeline()

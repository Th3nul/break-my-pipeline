import argparse
import logging
from contextlib import closing

from psycopg2.errors import UndefinedColumn

from pipeline.db import get_source_connection
from pipeline.load import run_pipeline
from pipeline.transform import run_transform
from pipeline.validate import run_validation

logger = logging.getLogger(__name__)


def run_healthy_pipeline():
    run_pipeline()
    run_transform()
    run_validation()


def negative_quantity_experiment():
    logger.info("Starting negative quantity experiment")

    with closing(get_source_connection()) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT order_item_id, quantity
                FROM order_items
                WHERE quantity > 0
                ORDER BY order_item_id
                LIMIT 1
            """)

            item = cur.fetchone()

            if item is None:
                raise RuntimeError("No eligible order item")

            item_id, original_quantity = item

        try:
            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE order_items
                    SET quantity = -1
                    WHERE order_item_id = %s
                """, (item_id,))

            conn.commit()

            logger.info(
                "Fault committed | order_item_id=%s",
                item_id,
            )

            run_pipeline()
            run_transform()

            try:
                run_validation()

            except RuntimeError as exc:
                if "positive_quantities" not in str(exc):
                    raise

                logger.info(
                    "EXPECTED VALIDATION FAILURE: %s",
                    exc,
                )

            else:
                raise AssertionError(
                    "Validation failed to detect negative quantity"
                )

        finally:
            conn.rollback()

            with conn.cursor() as cur:
                cur.execute("""
                    UPDATE order_items
                    SET quantity = %s
                    WHERE order_item_id = %s
                """, (original_quantity, item_id))

            conn.commit()

            logger.info("Original quantity restored")

            run_healthy_pipeline()

    logger.info("NEGATIVE QUANTITY EXPERIMENT PASSED")


def schema_drift_experiment():
    logger.info("Starting schema drift experiment")

    with closing(get_source_connection()) as conn:
        renamed = False

        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SET LOCAL lock_timeout = '5s'"
                )

                cur.execute("""
                    ALTER TABLE orders
                    RENAME COLUMN updated_at TO modified_at
                """)

            conn.commit()
            renamed = True

            logger.info("Source schema changed")

            try:
                run_pipeline()

            except UndefinedColumn as exc:
                logger.info(
                    "EXPECTED ETL FAILURE | SQLSTATE=%s",
                    exc.pgcode,
                )

            else:
                raise AssertionError(
                    "ETL failed to detect schema drift"
                )

        finally:
            conn.rollback()

            if renamed:
                with conn.cursor() as cur:
                    cur.execute("""
                        ALTER TABLE orders
                        RENAME COLUMN modified_at TO updated_at
                    """)

                conn.commit()

                logger.info("Original schema restored")

                run_healthy_pipeline()

    logger.info("SCHEMA DRIFT EXPERIMENT PASSED")


EXPERIMENTS = {
    "negative_quantity": negative_quantity_experiment,
    "schema_drift": schema_drift_experiment,
}


def main():
    parser = argparse.ArgumentParser(
        description="End-to-end pipeline failure experiments"
    )

    parser.add_argument(
        "--fault",
        required=True,
        choices=[*EXPERIMENTS, "all"],
    )

    parser.add_argument(
        "--confirm-local",
        action="store_true",
        help="Confirm this is an isolated local development database",
    )

    args = parser.parse_args()

    if not args.confirm_local:
        parser.error("--confirm-local is required")

    run_healthy_pipeline()

    experiments = (
        list(EXPERIMENTS)
        if args.fault == "all"
        else [args.fault]
    )

    for name in experiments:
        EXPERIMENTS[name]()

    logger.info("ALL REQUESTED EXPERIMENTS PASSED")


if __name__ == "__main__":
    main()

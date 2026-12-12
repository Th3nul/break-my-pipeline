import logging
from contextlib import closing
from pathlib import Path

from pipeline.db import get_warehouse_connection
from pipeline.load import LOCK_ID

logger = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parents[1]
TRANSFORM_SQL = ROOT_DIR / "sql" / "07_mart_transform.sql"


def run_transform():
    logger.info("Warehouse transformation started")

    with closing(get_warehouse_connection()) as conn:
        try:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT pg_try_advisory_xact_lock(%s)",
                    (LOCK_ID,),
                )

                if not cur.fetchone()[0]:
                    raise RuntimeError(
                        "Another warehouse operation is active"
                    )

                cur.execute(TRANSFORM_SQL.read_text())

                cur.execute("""
                    SELECT
                        COUNT(*),
                        COALESCE(SUM(quantity), 0),
                        COALESCE(SUM(gross_amount), 0),
                        COALESCE(SUM(net_revenue), 0)
                    FROM mart.fact_sales
                """)

                rows, units, gross, revenue = cur.fetchone()

            conn.commit()

            logger.info(
                "Transformation successful | "
                "rows=%s | units=%s | gross=%s | revenue=%s",
                rows,
                units,
                gross,
                revenue,
            )

            return {
                "rows": rows,
                "units": units,
                "gross": str(gross),
                "revenue": str(revenue),
            }

        except Exception:
            conn.rollback()
            logger.exception("Warehouse transformation failed")
            raise


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )

    run_transform()

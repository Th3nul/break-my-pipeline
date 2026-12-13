import logging
from contextlib import closing

from monitor.checks import CHECKS
from pipeline.db import get_warehouse_connection

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)

logger = logging.getLogger(__name__)


def run_monitoring():
    counts = {
        "pass": 0,
        "fail": 0,
        "warn": 0,
        "error": 0,
    }

    with closing(get_warehouse_connection()) as conn:
        conn.set_session(
            isolation_level="REPEATABLE READ"
        )

        with conn.cursor() as cur:
            cur.execute("""
                INSERT INTO ops.quality_runs
                DEFAULT VALUES
                RETURNING quality_run_id
            """)

            run_id = cur.fetchone()[0]
            conn.commit()

            logger.info(
                "Quality run %s started", run_id
            )

            for name, check in CHECKS.items():
                observed = None
                message = None

                cur.execute("SAVEPOINT quality_check")

                try:
                    cur.execute(check["sql"])
                    observed = cur.fetchone()[0]

                    if observed == 0:
                        status = "pass"

                    elif check["severity"] == "warning":
                        status = "warn"

                    else:
                        status = "fail"

                    message = f"Observed value: {observed}"

                except Exception as exc:
                    cur.execute(
                        "ROLLBACK TO SAVEPOINT quality_check"
                    )

                    status = "error"
                    message = type(exc).__name__

                cur.execute(
                    "RELEASE SAVEPOINT quality_check"
                )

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
                        %s, %s, %s, %s,
                        %s, %s, %s, %s
                    )
                """, (
                    run_id,
                    name,
                    check["category"],
                    check["severity"],
                    status,
                    observed,
                    0,
                    message,
                ))

                counts[status] += 1

                logger.info(
                    "%s | %s | %s",
                    name,
                    status.upper(),
                    message,
                )

            failures = counts["fail"] + counts["error"]

            if failures:
                run_status = "failed"
            elif counts["warn"]:
                run_status = "warning"
            else:
                run_status = "success"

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
                counts["pass"],
                failures,
                counts["warn"],
                run_id,
            ))

        conn.commit()

    logger.info(
        "Quality run %s completed | %s",
        run_id,
        counts,
    )

    if failures:
        raise RuntimeError(
            f"Quality run {run_id}: "
            f"{failures} failed checks"
        )

    return {
        "quality_run_id": run_id,
        "status": run_status,
        **counts,
    }


if __name__ == "__main__":
    run_monitoring()

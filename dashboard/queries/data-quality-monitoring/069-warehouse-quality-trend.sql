SELECT
    q.quality_run_id,
    ROUND(
        100.0 * q.passed_checks /
        NULLIF(
            q.passed_checks
            + q.failed_checks
            + q.warning_checks,
            0
        ),
        2
    ) AS quality_score
FROM ops.quality_runs q
WHERE q.finished_at IS NOT NULL
AND EXISTS (
    SELECT 1
    FROM ops.quality_results r
    WHERE r.quality_run_id = q.quality_run_id
    AND r.category <> 'reconciliation'
)
ORDER BY q.quality_run_id;

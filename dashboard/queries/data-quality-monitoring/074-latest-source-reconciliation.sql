SELECT
    check_name,
    status,
    observed_value,
    expected_value,
    checked_at
FROM ops.quality_results
WHERE category = 'reconciliation'
AND quality_run_id = (
    SELECT MAX(q.quality_run_id)
    FROM ops.quality_runs q
    JOIN ops.quality_results r
        ON r.quality_run_id = q.quality_run_id
    WHERE r.category = 'reconciliation'
    AND q.finished_at IS NOT NULL
)
ORDER BY check_name;

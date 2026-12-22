SELECT
    quality_run_id,
    checked_at,
    check_name,
    category,
    severity,
    status,
    observed_value,
    expected_value,
    message
FROM ops.quality_results
WHERE status IN ('fail', 'warn', 'error')
ORDER BY checked_at DESC
LIMIT 30;

SELECT
    quality_run_id,
    check_name,
    category,
    status,
    observed_value,
    expected_value,
    checked_at,
    message
FROM ops.quality_results
WHERE status IN ('fail', 'error')
ORDER BY checked_at DESC
LIMIT 30;

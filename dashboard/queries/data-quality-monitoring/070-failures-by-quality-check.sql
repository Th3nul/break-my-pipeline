SELECT
    check_name,
    COUNT(*) AS failure_count
FROM ops.quality_results
WHERE status IN ('fail', 'error')
GROUP BY check_name
ORDER BY failure_count DESC;

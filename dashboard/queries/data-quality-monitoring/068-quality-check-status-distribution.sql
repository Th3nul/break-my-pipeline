SELECT
    status,
    COUNT(*) AS check_count
FROM ops.quality_results
GROUP BY status
ORDER BY check_count DESC;

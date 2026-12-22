SELECT
    checked_at::date AS check_date,
    COUNT(*) FILTER (
        WHERE status = 'pass'
    ) AS passed,
    COUNT(*) FILTER (
        WHERE status IN ('fail', 'error')
    ) AS failed,
    COUNT(*) FILTER (
        WHERE status = 'warn'
    ) AS warnings
FROM ops.quality_results
GROUP BY checked_at::date
ORDER BY check_date;

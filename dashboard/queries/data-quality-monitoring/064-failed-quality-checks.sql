SELECT COUNT(*) AS failed_checks
FROM ops.quality_results
WHERE status IN ('fail', 'error');

SELECT COUNT(*) AS passed_checks
FROM ops.quality_results
WHERE status = 'pass';

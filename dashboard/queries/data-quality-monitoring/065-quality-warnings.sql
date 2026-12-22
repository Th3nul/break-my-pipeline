SELECT COUNT(*) AS warning_checks
FROM ops.quality_results
WHERE status = 'warn';

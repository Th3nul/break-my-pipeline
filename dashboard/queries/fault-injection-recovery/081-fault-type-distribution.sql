SELECT
    fault_type,
    COUNT(*) AS total_attempts
FROM ops.fault_runs
GROUP BY fault_type
ORDER BY total_attempts DESC;

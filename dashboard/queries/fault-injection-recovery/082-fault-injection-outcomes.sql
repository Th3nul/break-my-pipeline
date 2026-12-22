SELECT
    status,
    COUNT(*) AS total
FROM ops.fault_runs
GROUP BY status
ORDER BY total DESC;

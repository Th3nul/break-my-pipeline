SELECT
    fault_type,
    ROUND(
        AVG(EXTRACT(EPOCH FROM finished_at - started_at)),
        3
    ) AS average_seconds
FROM ops.fault_runs
WHERE finished_at IS NOT NULL
GROUP BY fault_type
ORDER BY average_seconds DESC;

SELECT ROUND(
    AVG(EXTRACT(EPOCH FROM finished_at - started_at)),
    3
) AS average_execution_seconds
FROM ops.fault_runs
WHERE finished_at IS NOT NULL;

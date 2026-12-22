SELECT
    status,
    COUNT(*) AS run_count
FROM ops.pipeline_runs
GROUP BY status
ORDER BY run_count DESC;

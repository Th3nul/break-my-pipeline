SELECT
    run_id,
    ROUND(
        EXTRACT(EPOCH FROM (finished_at - started_at)),
        2
    ) AS duration_seconds
FROM ops.pipeline_runs
WHERE finished_at IS NOT NULL
ORDER BY run_id;

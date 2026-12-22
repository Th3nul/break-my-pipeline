SELECT ROUND(
    AVG(EXTRACT(EPOCH FROM (finished_at - started_at))),
    2
) AS average_duration_seconds
FROM ops.pipeline_runs
WHERE status = 'success';

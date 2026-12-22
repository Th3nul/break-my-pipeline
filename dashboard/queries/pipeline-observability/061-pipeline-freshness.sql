SELECT ROUND(
    EXTRACT(EPOCH FROM (
        NOW() - MAX(finished_at)
    )) / 60,
    2
) AS minutes_since_last_success
FROM ops.pipeline_runs
WHERE status = 'success';

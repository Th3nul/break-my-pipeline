SELECT
    run_id,
    pipeline_name,
    started_at,
    finished_at,
    error_message
FROM ops.pipeline_runs
WHERE status = 'failed'
ORDER BY started_at DESC
LIMIT 20;

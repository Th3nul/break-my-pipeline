SELECT COUNT(*) AS successful_runs
FROM ops.pipeline_runs
WHERE status = 'success';

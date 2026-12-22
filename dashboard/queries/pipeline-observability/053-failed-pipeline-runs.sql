SELECT COUNT(*) AS failed_runs
FROM ops.pipeline_runs
WHERE status = 'failed';

SELECT
    started_at::date AS run_date,
    COUNT(*) FILTER (
        WHERE status = 'success'
    ) AS successful_runs,
    COUNT(*) FILTER (
        WHERE status = 'failed'
    ) AS failed_runs
FROM ops.pipeline_runs
GROUP BY started_at::date
ORDER BY run_date;

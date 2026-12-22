SELECT ROUND(
    100.0 * COUNT(*) FILTER (WHERE status = 'success')
    / NULLIF(COUNT(*) FILTER (
        WHERE status IN ('success', 'failed')
    ), 0),
    2
) AS success_rate
FROM ops.pipeline_runs;

SELECT
    run_id,
    rows_extracted,
    rows_loaded
FROM ops.pipeline_runs
WHERE status = 'success'
ORDER BY run_id;

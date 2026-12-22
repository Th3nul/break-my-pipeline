SELECT
    fault_id,
    fault_type,
    target_table,
    description,
    status,
    affected_rows,
    rolled_back,
    started_at,
    finished_at,
    error_message
FROM ops.fault_runs
ORDER BY started_at DESC
LIMIT 30;

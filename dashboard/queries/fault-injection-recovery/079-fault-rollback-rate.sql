SELECT ROUND(
    100.0 * COUNT(*) FILTER (WHERE rolled_back)
    / NULLIF(COUNT(*), 0),
    2
) AS rollback_rate
FROM ops.fault_runs
WHERE finished_at IS NOT NULL;

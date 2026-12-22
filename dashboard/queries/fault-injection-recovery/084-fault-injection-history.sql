SELECT
    started_at::date AS fault_date,
    COUNT(*) FILTER (
        WHERE status = 'injected'
    ) AS injected,
    COUNT(*) FILTER (
        WHERE status = 'blocked'
    ) AS blocked,
    COUNT(*) FILTER (
        WHERE status = 'failed'
    ) AS failed
FROM ops.fault_runs
GROUP BY started_at::date
ORDER BY fault_date;

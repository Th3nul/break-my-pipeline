SELECT COUNT(*) AS blocked_faults
FROM ops.fault_runs
WHERE status = 'blocked';

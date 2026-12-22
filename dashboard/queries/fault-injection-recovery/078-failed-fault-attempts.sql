SELECT COUNT(*) AS failed_attempts
FROM ops.fault_runs
WHERE status = 'failed';

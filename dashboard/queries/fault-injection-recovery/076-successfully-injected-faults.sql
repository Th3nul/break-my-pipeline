SELECT COUNT(*) AS injected_faults
FROM ops.fault_runs
WHERE status = 'injected';

BEGIN;

CREATE SCHEMA IF NOT EXISTS ops;

CREATE TABLE IF NOT EXISTS ops.fault_runs (
    fault_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    fault_type TEXT NOT NULL,
    target_table TEXT NOT NULL,
    description TEXT NOT NULL,
    started_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'running'
        CHECK (status IN (
            'running',
            'injected',
            'blocked',
            'failed'
        )),
    affected_rows INTEGER NOT NULL DEFAULT 0,
    rolled_back BOOLEAN NOT NULL DEFAULT FALSE,
    error_message TEXT
);

CREATE INDEX IF NOT EXISTS idx_fault_runs_started_at
    ON ops.fault_runs (started_at DESC);

CREATE INDEX IF NOT EXISTS idx_fault_runs_type
    ON ops.fault_runs (fault_type);

COMMIT;

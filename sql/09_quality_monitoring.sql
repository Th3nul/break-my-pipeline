BEGIN;

CREATE TABLE IF NOT EXISTS ops.quality_runs (
    quality_run_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    started_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    finished_at TIMESTAMPTZ,
    status TEXT NOT NULL DEFAULT 'running'
        CHECK (status IN (
            'running', 'success', 'warning', 'failed'
        )),
    passed_checks INTEGER NOT NULL DEFAULT 0,
    failed_checks INTEGER NOT NULL DEFAULT 0,
    warning_checks INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS ops.quality_results (
    result_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    quality_run_id BIGINT NOT NULL
        REFERENCES ops.quality_runs(quality_run_id),
    check_name TEXT NOT NULL,
    category TEXT NOT NULL,
    severity TEXT NOT NULL
        CHECK (severity IN ('error', 'warning')),
    status TEXT NOT NULL
        CHECK (status IN ('pass', 'fail', 'warn', 'error')),
    observed_value NUMERIC,
    expected_value NUMERIC,
    message TEXT,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT clock_timestamp(),
    UNIQUE (quality_run_id, check_name)
);

CREATE INDEX IF NOT EXISTS idx_quality_results_run
    ON ops.quality_results (quality_run_id);

CREATE INDEX IF NOT EXISTS idx_quality_results_status
    ON ops.quality_results (status, checked_at DESC);

CREATE OR REPLACE VIEW ops.quality_alerts AS
SELECT *
FROM ops.quality_results
WHERE status IN ('fail', 'warn', 'error');

COMMIT;

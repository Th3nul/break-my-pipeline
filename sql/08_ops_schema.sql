CREATE SCHEMA IF NOT EXISTS ops;

CREATE TABLE IF NOT EXISTS ops.simulator_runs (
    sim_date DATE PRIMARY KEY,
    orders_created INT NOT NULL,
    refunds_applied INT NOT NULL,
    seed INT,
    run_at TIMESTAMP NOT NULL DEFAULT now()
);
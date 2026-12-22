# Progress Log

## Week 1 (24 Nov - 30 Nov)

**Built**
- Set up WSL2, Docker Desktop, Git, and a PostgreSQL container
- Created the `shop_app` source database (customers, products, orders, order_items) and a seed script
- Added manual test orders and wrote analytics queries (revenue, top products, daily revenue)
- Learned CTEs and wrote a first duplicate-order detector that runs inside a rolled-back transaction

**What broke or surprised me**
- Two PostgreSQL servers (Windows and Docker) were listening on port 5432, so my tools connected to the wrong one. Fixed by mapping Docker to port 5433.
- Windows Python could not run the project that lives in WSL, so I moved to the Ubuntu terminal with a virtual environment.
- A failed insert still used up sequence numbers, so I reset with TRUNCATE ... RESTART IDENTITY.
- My seed script had the database password hard-coded. I moved settings into a .env file that Git ignores.

**What I learned**
- CTEs make multi-step queries readable, and dbt models are built the same way
- Pipeline scripts must be safe to run twice (the seed script now refuses to seed again)
- Credentials belong in environment files, not in code

## Completed

- Practised ROW_NUMBER() and PARTITION BY.
- Used RANK() to rank customers by order count.
- Analysed query execution plans using EXPLAIN.
- Measured query execution using EXPLAIN ANALYZE.

## Next

- Week 2: Build the automated e-commerce order simulator.
## Week 3 - Incremental Data Pipeline

Completed on December 12, 2026.

### Built

- Separate PostgreSQL warehouse database
- Raw, operational and analytical schemas
- Python extraction and loading pipeline
- Incremental watermark-based order ingestion
- Full-refresh loading for smaller tables
- Historical order version retention
- Transaction rollback and failure recovery
- Pipeline execution history
- Concurrent execution protection

### Verified

- Initial load of 11,067 records
- Duplicate prevention on repeated execution
- Incremental refund processing
- Historical order version retention
- Intentional failure and successful recovery
- 25 automated tests passing

### Key Concepts

- Incremental ETL
- Watermarks and overlap windows
- Idempotency
- Composite primary keys
- Transaction management
- Advisory locks
- Bulk insertion
- Integration testing

## Week 4 - Dimensional Modeling and Airflow

Completed: 2026-12-12.

### Built

- Analytical star schema with four dimensions and one fact table.
- Latest-order-version selection.
- Transactional SQL warehouse transformations.
- Python transformation and validation modules.
- End-to-end ETL runner.
- Apache Airflow 2.11.0 with LocalExecutor.
- Separate Airflow metadata database.
- Hourly warehouse ETL DAG with retries and task dependencies.
- Seven warehouse validation checks.

### Verified

- 6865 fact records and 8125 units.
- Gross amount: 1020762.82.
- Net revenue: 913020.94.
- Successful scheduled and manually triggered DAG runs.
- Transformation idempotency at business-total level.
- Transaction rollback after intentional failure.
- Detection and recovery from intentional warehouse corruption.
- All 32 automated tests passed.

### Challenges Resolved

- Slow dependency downloads avoided by using compatible
  dependencies already installed in the official Airflow image.
- Initial webserver startup recovered automatically.
- DAG discovery verified through the metadata database and UI.

### Milestone

Four of eight original project milestones completed
after final repository verification and commit.

## Week 5 - Fault Injection and Pipeline Resilience

Completed: 2026-12-13

### Implemented

- Local source and warehouse database backups.
- Persistent fault execution history in ops.fault_runs.
- Python command-line fault injection tool.
- Seven controlled fault scenarios.
- Transaction rollback and source integrity verification.
- End-to-end negative quantity and schema drift experiments.
- Source restoration and pipeline recovery.
- Nine additional automated integration tests.
- Fault injection architecture and usage documentation.

### Verified Results

- Seven isolated fault scenarios behaved as expected.
- Both end-to-end failure experiments passed.
- All 41 automated tests passed.
- All seven warehouse validation checks passed.
- Source orders preserved: 3952.
- Source order items preserved: 6865.
- Warehouse fact records: 6865.
- Recovered net revenue: 913020.94.

### Next Milestone

Week 6: Data quality monitoring, dbt transformations,
persistent validation results, and anomaly detection.

## Week 6 - Data Quality Monitoring and dbt

### Implemented

- Configured dbt with PostgreSQL.
- Created four staging models and two analytical models.
- Implemented generic and custom dbt data quality tests.
- Created persistent quality run and result tables.
- Implemented 16 warehouse monitoring checks.
- Implemented four cross-database reconciliation checks.
- Added statistical order volume and revenue anomaly detection.
- Added freshness and late-arrival detection.
- Integrated dbt and monitoring into Apache Airflow.
- Isolated dbt dependencies inside the Airflow image.
- Added 10 automated Python monitoring tests.
- Implemented controlled monitoring failure and recovery experiments.
- Documented architecture, execution and known limitations.

### Next Milestone

Week 7 - Metabase dashboards and pipeline observability.

## Week 7 - Analytics and Observability

### Implemented

- Deployed Metabase with persistent PostgreSQL metadata.
- Configured separate application and warehouse reader roles.
- Restricted analytical access to approved relations.
- Built four project dashboards containing 46 cards.
- Added business, pipeline, quality and fault visualizations.
- Verified dashboard metadata persistence across restart.
- Created a private metadata database backup.
- Resolved dbt table-rebuild permission loss using post-hooks.
- Implemented automated dashboard SQL and JSON export.
- Added structural and deterministic export validation.
- Executed all exported SQL queries as the restricted reader.
- Implemented secure secret initialization.
- Automated database provisioning and service startup.
- Documented architecture, security and reconstruction.

### Verification Results

| Check | Result |
|---|---|
| Project dashboards | 4 |
| Dashboard cards | 46 |
| Exported SQL queries | 46 |
| SQL execution tests | 46 passed, 0 failed |
| Dashboard JSON definitions | 4 |
| Deterministic export | Passed |
| Sensitive-pattern scan | 0 findings across 51 files |
| Existing credential preservation | Passed |
| Database provisioning idempotency | Passed |
| Unified Metabase startup | Passed |
| Metadata backup archive readability | Passed |

### Outstanding Integration Checks

- Fresh-install dashboard reconstruction.
- Full metadata backup restoration.
- Browser-level dashboard rendering verification.
- Airflow execution of updated dbt permission hooks.
- Final end-to-end pipeline regression testing.

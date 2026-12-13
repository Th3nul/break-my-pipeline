# Data Quality Monitoring and dbt

## Overview

The pipeline uses dbt and Python-based monitoring to detect
data quality problems, maintain historical quality results,
and identify discrepancies between the source and warehouse.

## Technology Stack

- dbt-core 1.10.0
- dbt-postgres 1.9.0
- PostgreSQL 16
- Apache Airflow 2.11.0
- Python and pytest

## dbt Architecture

The dbt project uses the analytics schema independently
of the existing dimensional mart.

### Staging Models

- stg_customers
- stg_products
- stg_orders
- stg_order_items

### Analytical Models

- fct_sales
- daily_sales

Staging models are materialized as views.
Analytical models are materialized as tables.

The latest order version is selected using ROW_NUMBER.

## Data Lineage

```mermaid
flowchart TD
    A[Source PostgreSQL] --> B[Incremental ETL]
    B --> C[Raw Warehouse]
    C --> D[Dimensional Mart]
    C --> E[dbt Staging Models]
    E --> F[dbt Sales Fact]
    F --> G[Daily Sales]
    D --> H[Quality Monitoring]
    G --> H
    A --> I[Source Reconciliation]
    C --> I
    H --> J[Quality History]
    I --> J
    J --> K[Metabase Dashboard]
```

Metabase dashboard integration is planned for Week 7.

## Automated dbt Tests

The dbt project implements:

- Unique identifiers
- Required values
- Referential integrity
- Accepted order statuses
- Positive quantities and prices
- Timestamp consistency
- Revenue calculation accuracy
- Fact row count reconciliation
- Potential duplicate detection

## Persistent Monitoring

The monitoring engine implements 16 warehouse checks
and four cross-database reconciliation checks.

Results are stored in:

- ops.quality_runs
- ops.quality_results
- ops.quality_alerts (view)

Each result records the check name, category, severity,
observed value, expected value, status and timestamp.

Critical failures raise exceptions after results are committed.

## Anomaly Detection

Daily order volumes and revenue are compared against
the previous seven observed sales days.

Values exceeding three standard deviations from the
rolling average generate warnings.

Pipeline freshness uses a two-hour threshold.

## Late-Arrival Detection

Source order identifiers and update timestamps are compared
against the latest versions in the raw warehouse.

Records older than the incremental watermark overlap
are identified as potentially missed late arrivals.

## Airflow Integration

The warehouse_etl DAG contains six tasks:

1. extract_and_load
2. transform_warehouse
3. build_dbt_models
4. monitor_data_quality
5. reconcile_source
6. validate_warehouse

dbt runs inside an isolated virtual environment within
the Airflow container to prevent dependency conflicts.

Monitoring tasks use ALL_DONE trigger rules to collect
diagnostic information after upstream failures.

Final validation requires all upstream tasks to succeed.

## Execution

Run from the repository root with the environment configured.

```bash
dbt build --project-dir dbt --profiles-dir dbt
python -m monitor.run
python -m monitor.reconcile
python -m pytest -q
```

## Controlled Failure Experiments

The monitoring experiment supports:

- Negative quantity detection
- Persistent failure recording
- Late-arriving order detection
- Restoration of original data
- Post-recovery validation

Run only against the local development databases,
with Airflow and other database writers stopped.

```bash
python -m monitor.experiment --confirm-local
```

## Known Limitations

- Anomaly detection does not account for seasonality.
- Duplicate detection is heuristic.
- Cross-database reconciliation is timestamp-based.
- Concurrent writes may produce reconciliation discrepancies.
- Late-arriving records are detected but not automatically repaired.
- Alerts are persisted in PostgreSQL without external notifications.
- Forced termination may interrupt experimental data restoration.
- Failed upstream transformations may leave stale analytical data.
- Monitoring history is intended for local demonstration.

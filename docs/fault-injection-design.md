# Fault Injection and Pipeline Resilience

## Overview

The fault injection subsystem deliberately introduces
controlled failures into the local PostgreSQL source
database to evaluate pipeline resilience, data quality,
transaction safety, and recovery.

## Components

| Component | Responsibility |
|---|---|
| injector/inject.py | Transaction-isolated fault injection |
| injector/experiment.py | End-to-end pipeline failure experiments |
| sql/08_fault_tracking.sql | Fault execution audit history |
| tests/test_injector.py | Automated fault and rollback tests |
| ops.fault_runs | Persistent fault experiment records |

## Fault Scenarios

| Scenario | Observed source behavior |
|---|---|
| Duplicate primary key | Rejected with SQLSTATE 23505 |
| Duplicate business record | Accepted |
| Missing customer | Accepted |
| Negative quantity | Accepted |
| Invalid order status | Accepted |
| Late-arriving order | Accepted |
| Schema drift | Accepted temporarily |

All seven isolated experiments roll back their changes.

## Architecture

```mermaid
flowchart TD
    A[Fault Injector] --> B[Source PostgreSQL]
    B --> C[Incremental ETL]
    C --> D[Raw Warehouse]
    D --> E[Dimensional Transformation]
    E --> F[Data Validation]
    A --> G[Fault Audit History]
    F --> H[Failure Detection]
    H --> I[Source Restoration]
    I --> C
```

## Usage

Run from the project root with the virtual environment
activated and the local PostgreSQL service running.

Initialize fault tracking:

```bash
docker exec -i break-pipeline-db \
    psql -v ON_ERROR_STOP=1 -U dev -d warehouse \
    < sql/08_fault_tracking.sql
```

Run isolated fault scenarios:

```bash
python -m injector.inject --fault all
```

Run end-to-end experiments:

```bash
python -m injector.experiment \
    --fault all --confirm-local
```

Run automated tests:

```bash
python -m pytest tests/ -v
```

## End-to-End Experiments

### Negative Quantity

1. Commit an invalid quantity to a source order item.
2. Execute extraction and loading.
3. Transform the warehouse.
4. Detect the invalid quantity during validation.
5. Restore the original source value.
6. Rebuild and validate the warehouse.

### Schema Drift

1. Temporarily rename orders.updated_at.
2. Execute the incremental ETL pipeline.
3. Detect the missing column.
4. Roll back the failed warehouse load.
5. Restore the original source schema.
6. Rerun the pipeline and validate recovery.

## Verified Results

- Seven isolated fault scenarios behaved as expected.
- All isolated source changes were rolled back.
- Both end-to-end failure experiments passed.
- All 41 automated tests passed.
- All seven warehouse validation checks passed.
- Recovered fact records: 6865.
- Recovered total units: 8125.
- Recovered gross amount: 1020762.82.
- Recovered net revenue: 913020.94.

## Safety Controls

- Experiments are intended only for local development.
- Stop Airflow and other database writers before testing.
- Create source and warehouse backups before experiments.
- Keep backup archives excluded from Git.
- Use transaction rollback for isolated scenarios.
- Attempt source restoration using finally blocks.
- Require explicit local confirmation for committed faults.

## Known Limitations

- Isolated fault experiments do not exercise downstream ETL.
- Only two scenarios currently have end-to-end experiments.
- Duplicate business records require additional quality rules.
- Late arrivals outside the watermark overlap can be missed.
- Validation currently occurs after mart publication.
- Forced process termination can interrupt source restoration.
- Backup archives were inspected but full restoration is untested.
- Fault history and ETL history are not yet correlated.
- Downstream validation failures need persistent monitoring.

These limitations inform the next monitoring and data
quality development milestone.

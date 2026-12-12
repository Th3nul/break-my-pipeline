# Incremental Data Pipeline

## Overview

The pipeline transfers transactional data from the
shop_app database into a separate warehouse database
within the same PostgreSQL container.

## Loading Strategies

| Table | Strategy |
|---|---|
| customers | Full refresh |
| products | Full refresh |
| order_items | Full refresh |
| orders | Incremental versioned ingestion |

## Incremental Loading

Orders are extracted using an updated_at watermark
with a five-minute overlap.

The composite primary key (order_id, updated_at)
prevents duplicate versions during repeated execution.

Historical order versions are preserved when observed
by the pipeline.

## Reliability

- Transactional warehouse loading
- Automatic rollback on failure
- PostgreSQL advisory locking
- Consistent source snapshots
- Idempotent order ingestion
- Persistent execution history
- Watermark management
- Error logging

## Validation Results

- Initial ingestion: 11,067 records
- Repeated ingestion: no duplicate order versions
- Incremental refund: one new historical version
- Intentional SQL failure: rollback verified
- Subsequent execution: successful recovery
- Automated test suite: 25 passing tests

## Execution

Initialize the warehouse using
sql/05_warehouse_schema.sql after creating the
warehouse database.

Run the pipeline from the repository root:

    python -m pipeline.load

Run the automated tests:

    python -m pytest tests/ -v

## Limitations

- Full refreshes are suitable for the current data volume.
- Extraction currently uses in-memory batches.
- Updates older than the watermark overlap may be missed.
- Historical versions overwritten before extraction
  cannot be recovered.
- Source deletions are not propagated for orders.
- Integration tests require development databases.
- Hard process termination may leave a run marked running.

## Future Improvements

- Apache Airflow orchestration
- Dimensional data modeling
- Automated data quality monitoring
- Controlled fault injection
- Business intelligence dashboards

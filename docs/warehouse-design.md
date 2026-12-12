# Warehouse Design and Pipeline Orchestration

## Overview

The warehouse converts operational e-commerce data into
an analytical star schema using PostgreSQL, Python and
Apache Airflow.

## Architecture

```mermaid
flowchart TD
    A[Shop Application Database] --> B[Incremental ETL]
    B --> C[Raw Warehouse Schema]
    C --> D[SQL Transformation]
    D --> E[Dimensional Star Schema]
    E --> F[Warehouse Validation]
    G[Apache Airflow] -. Orchestrates .-> B
    G -. Orchestrates .-> D
    G -. Orchestrates .-> F
```

## Dimensional Model

```mermaid
erDiagram
    DIM_CUSTOMER ||--o{ FACT_SALES : customer
    DIM_PRODUCT ||--o{ FACT_SALES : product
    DIM_DATE ||--o{ FACT_SALES : date
    DIM_STATUS ||--o{ FACT_SALES : status
```

| Table | Purpose |
|---|---|
| mart.fact_sales | Order-item-level sales facts |
| mart.dim_customer | Customer attributes |
| mart.dim_product | Product attributes |
| mart.dim_date | Calendar attributes |
| mart.dim_status | Order status and revenue eligibility |
| mart.latest_orders | Latest observed version of each order |

## Fact Table Grain

One record per order item.

Gross amount is calculated as quantity multiplied by
the original order-item unit price.

Net revenue includes completed orders only. Cancelled,
refunded and placed orders contribute zero net revenue.

This is a simplified analytical revenue model, not
a complete accounting or cash-flow system.

## Transformation Strategy

- Full refresh of dimensions and fact tables.
- Latest order versions selected using PostgreSQL DISTINCT ON.
- Transactional transformations.
- Rollback on transformation failure.
- Advisory locking to prevent concurrent warehouse writes.
- Type 1 dimension updates.
- Repeatable business results when source data is unchanged.

## Airflow Orchestration

- Apache Airflow 2.11.0.
- Python 3.12.
- LocalExecutor.
- Dedicated PostgreSQL metadata database.
- Hourly scheduling.
- Two retries with a two-minute delay.
- Ten-minute task execution timeout.
- Maximum one active DAG run.
- Catchup disabled.

### DAG

```mermaid
flowchart LR
    A[extract_and_load] --> B[transform_warehouse]
    B --> C[validate_warehouse]
```

## Warehouse Validation

1. Fact row count reconciliation.
2. Unique order-item identifiers.
3. Positive quantities.
4. Gross amount reconciliation.
5. Net revenue reconciliation.
6. Zero revenue for non-completed orders.
7. Order status consistency.

## Verified Results

Verification date: 2026-12-12.

| Metric | Result |
|---|---:|
| Fact records | 6865 |
| Total units | 8125 |
| Gross amount | 1020762.82 |
| Net revenue | 913020.94 |
| Warehouse validation checks | 7 passed |
| Automated tests | 32 passed |
| Verified Airflow runs | 2 successful |

## Limitations

- Full-refresh transformations are suitable for the current
  dataset but may require incremental processing at scale.
- Dimensions do not preserve historical attribute changes.
- ETL and transformation use separate transactions.
- External warehouse writers must not interfere between DAG tasks.
- Integration tests operate against the local development database.
- Idempotency tests compare business totals, not every field.
- Airflow configuration and credentials are for local development.
- Dedicated data quality monitoring and fault injection will
  be implemented in later milestones.

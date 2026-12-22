# Metabase Analytics and Observability Design

## Objective

Provide a visual analytics and observability layer for the
Break My Pipeline data engineering platform.

The analytics layer exposes business performance,
operational pipeline history, data quality results and
controlled fault-injection experiment outcomes.

## Architecture

```mermaid
flowchart LR
    A[Source PostgreSQL] --> B[Incremental ETL]
    B --> C[Raw Warehouse]
    C --> D[Dimensional Mart]
    C --> E[dbt Analytics]
    B --> F[Operational Metadata]
    G[Quality Monitoring] --> F
    H[Fault Injector] --> F
    D --> I[Restricted Reader]
    E --> I
    F --> I
    I --> J[Metabase]
    J --> K[Metabase Metadata Database]
    K --> L[Dashboard Export Utility]
    L --> M[Version-Controlled SQL and JSON]
```

## Deployment

Metabase runs as a Docker container using a pinned image
digest.

The service is bound to localhost on port 3000.

Its application metadata is stored in a dedicated
PostgreSQL database rather than an embedded application
database.

This allows dashboard definitions and saved questions to
persist independently of the Metabase container lifecycle.

## Database Security

Separate accounts isolate application metadata operations
from analytical warehouse access.

The metabase_app account owns the application database.

The metabase_reader account receives schema usage and
explicit SELECT privileges on approved analytical and
operational relations.

The reader is configured with read-only transactions by
default.

No direct access is intentionally granted to raw customer
records or the customer dimension.

Neither account requires superuser, database creation,
role creation, replication or row-level security bypass
privileges.

The current configuration is intended for local development,
not unrestricted production deployment.

## Dashboard Design

### Business Analytics Overview

Eleven cards present revenue, order volume, completed
orders, average order value, refund rate, product
performance and order status distribution.

Revenue includes completed orders only.

Refund and cancellation trends use order creation dates
and the latest recorded order status rather than the
actual refund or cancellation event date.

### Pipeline Observability

Eleven cards present pipeline execution counts, success
rates, execution durations, extraction and loading
volumes, freshness and recent failures.

These metrics describe the recorded ETL load operations,
not the complete Airflow DAG execution history.

Historical failures may include intentional experiments
and automated tests.

### Data Quality Monitoring

Twelve cards present quality-check outcomes, historical
pass rates, alerts, warehouse quality scores and source
reconciliation results.

Warehouse monitoring and source reconciliation are
recorded as separate quality-run categories.

Warnings represent advisory conditions rather than
confirmed pipeline failures.

### Fault Injection and Recovery

Twelve cards present recorded fault attempts, injected
and blocked outcomes, rollback status, execution durations
and historical data quality failures.

The recorded rollback rate describes audited fault
injection attempts.

Fault and quality records do not currently share a
correlation identifier, so the dashboard does not claim
an end-to-end fault detection or recovery rate.

## dbt Permission Persistence

Rebuilding dbt analytical tables initially removed the
reader's SELECT privileges.

A reusable grant_metabase_read macro was introduced.

Post-hooks apply the required privileges to:

- analytics.fct_sales
- analytics.daily_sales

The macro checks whether the reader role exists before
issuing grants.

This allows dbt execution before Metabase provisioning.

Repeated dbt builds verified that the intended SELECT
privileges survived table replacement.

The absent-role branch and Airflow execution of the
updated hooks require additional integration testing.

## Reproducibility

The project includes utilities for:

- Secure local credential initialization.
- Database role and permission provisioning.
- Unified service startup.
- Dashboard metadata export.
- Export structure validation.

The custom dashboard export contains native SQL,
visualization settings, dashboard layouts and question
mappings.

The exported assets can be reviewed and version-controlled
without publishing the complete application database.

## Validation

The implemented analytics layer was verified through:

- Metadata persistence across container restart.
- Database privilege inspection.
- Repeated dbt builds.
- Metadata backup archive validation.
- Dashboard inventory inspection.
- SQL and JSON consistency validation.
- Deterministic export checksum comparison.
- Successful execution of all 46 exported SQL queries
  using the restricted warehouse reader.
- Initial sensitive-pattern scanning.
- Repeated database provisioning.
- Unified service startup and health verification.

## Operational Constraints

The development environment uses a resource-constrained
WSL2 installation.

Metabase and Airflow may be operated separately during
development to reduce memory pressure.

Full concurrent-stack resource testing remains pending.

## Future Improvements

- Automated dashboard reconstruction.
- Fresh-install integration testing.
- Full metadata backup restoration testing.
- Automated visualization rendering checks.
- Comprehensive credential and permission auditing.
- Fault-to-quality event correlation.
- Production-grade secret management.
- External alert delivery.

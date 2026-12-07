
# Break My Pipeline — System Architecture

## Overview

Break My Pipeline is an e-commerce data engineering project designed to simulate realistic business data, build data pipelines, introduce data failures, and monitor data quality.

The architecture is developed incrementally. Implemented components are distinguished from planned components.

## Current Architecture

```mermaid
flowchart TB
    subgraph SOURCE["Data Generation"]
        SEED["Python Seed Script"]
        SIM["Python Order Simulator"]
    end

    subgraph INFRA["Infrastructure"]
        DOCKER["Docker Compose"]
        DB[("PostgreSQL 16")]
        VOLUME[("Persistent Docker Volume")]
    end

    subgraph VALIDATION["Testing"]
        TESTS["Pytest Automated Tests"]
        SQL["SQL Analytics and Quality Queries"]
    end

    SEED --> DB
    SIM -->|"psycopg2 connection"| DB
    DOCKER --> DB
    DB <--> VOLUME
    TESTS -.->|"Test simulator logic"| SIM
    SQL --> DB

    classDef implemented fill:#dcfce7,stroke:#16a34a,color:#14532d
    class SEED,SIM,DOCKER,DB,VOLUME,TESTS,SQL implemented
```

## Planned Architecture

```mermaid
flowchart TB
    SIM["Python Data Simulator"]
    DB[("PostgreSQL")]
    INJECT["Fault Injection"]
    AIRFLOW["Apache Airflow"]
    DBT["dbt Transformations"]
    MONITOR["Data Quality Monitoring"]
    DASH["Metabase Dashboard"]

    SIM --> DB
    INJECT -->|"Introduce data failures"| DB
    DB --> AIRFLOW
    AIRFLOW --> DBT
    DBT --> MONITOR
    MONITOR --> DASH

    classDef planned fill:#fef3c7,stroke:#d97706,color:#78350f
    class INJECT,AIRFLOW,DBT,MONITOR,DASH planned
```

## Component Responsibilities

| Component | Responsibility | Status |
|---|---|---|
| Python Simulator | Generate realistic e-commerce orders | Implemented |
| Python Seed Script | Populate initial customers and products | Implemented |
| PostgreSQL | Store customers, products, orders and order items | Implemented |
| Docker Compose | Run PostgreSQL in a container | Implemented |
| Pytest | Test simulator behaviour | Implemented |
| SQL | Query and analyse e-commerce data | Implemented |
| Fault Injector | Introduce controlled data failures | Planned |
| Apache Airflow | Orchestrate pipeline execution | Planned |
| dbt | Transform raw data into analytical models | Planned |
| Data Quality Monitor | Detect and report pipeline issues | Planned |
| Metabase | Visualise pipeline health and metrics | Planned |

## Data Flow

1. The Python seed script creates initial customers and products.
2. The Python simulator generates realistic orders and order items.
3. The simulator connects to PostgreSQL using `psycopg2`.
4. PostgreSQL stores the generated e-commerce data.
5. SQL queries analyse revenue, orders and data quality.
6. Automated tests validate simulator functionality.

As development progresses, fault injection, orchestration, transformations, monitoring and visualisation will extend this data flow.

## Infrastructure

- **Database:** PostgreSQL 16 Alpine
- **Containerisation:** Docker Compose
- **Database connection:** psycopg2
- **Configuration:** Environment variables through `.env`
- **Persistence:** Docker named volume

## Project Development Approach

The system is developed incrementally, with each component implemented and tested before expanding the architecture.

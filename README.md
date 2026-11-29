# Break My Pipeline

An e-commerce data engineering project focused on building, testing, breaking, and monitoring data pipelines.

The project simulates an e-commerce data environment where realistic data failures can be introduced to test pipeline reliability, data quality, and recovery.

## Project Objectives

- Generate synthetic e-commerce data.
- Build reliable ETL/ELT pipelines.
- Implement data transformations.
- Introduce realistic data failures.
- Detect duplicates and data quality issues.
- Monitor pipeline performance and reliability.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Data generation and pipeline development |
| PostgreSQL | Relational database and data storage |
| Docker | Containerized environment |
| SQL | Data querying and transformation |
| Apache Airflow | Pipeline orchestration |
| dbt | Data transformation |
| Metabase | Data visualization |
| Git & GitHub | Version control |

## Current Progress

### Implemented

- Dockerized PostgreSQL environment.
- E-commerce database schema.
- Database seed script.
- Manual test data insertion.
- Revenue and product analytics queries.
- CTE-based SQL queries.
- Duplicate-order detection.
- Environment variable configuration.

### Planned

- Automated e-commerce order simulator.
- Data fault injection system.
- Automated ETL/ELT pipelines.
- Apache Airflow orchestration.
- dbt transformation models.
- Data quality monitoring.
- Metabase dashboard.

## Project Structure

```text
break-my-pipeline/
├── airflow/
│   └── dags/
├── dashboard/
├── dbt/
├── docs/
│   ├── screenshots/
│   ├── database-schema.md
│   ├── decisions.md
│   └── progress-log.md
├── injector/
├── monitor/
├── simulator/
│   └── seed.py
├── sql/
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Project Documentation

- Database schema: `docs/database-schema.md`
- Technical decisions: `docs/decisions.md`
- Development progress: `docs/progress-log.md`

## Project Status

Currently in the initial development stage.

Features and technologies will be implemented incrementally as the project progresses.

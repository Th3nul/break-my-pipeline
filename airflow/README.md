# Apache Airflow

Airflow orchestrates the warehouse ETL pipeline.

## Prerequisites

- Docker Desktop and Docker Compose.
- Initialized source and warehouse databases.
- Warehouse schema and mart schema applied.

Run the following commands from the repository root.

## Initialize

Start PostgreSQL:

```bash
docker compose up -d db
```

Create the metadata database if it does not exist:

```bash
docker exec break-pipeline-db psql -U dev -d postgres \
    -tAc "SELECT 1 FROM pg_database WHERE datname='airflow_meta'" |
    grep -qx 1 ||
docker exec break-pipeline-db createdb -U dev airflow_meta
```

Build the Airflow image:

```bash
docker compose -f docker-compose.yml \
    -f docker-compose.airflow.yml build airflow-webserver
```

Initialize Airflow:

```bash
docker compose -f docker-compose.yml \
    -f docker-compose.airflow.yml \
    run --rm airflow-webserver airflow db migrate
```

Create an administrator account once:

```bash
docker compose -f docker-compose.yml \
    -f docker-compose.airflow.yml \
    run --rm airflow-webserver airflow users create \
    --username admin \
    --firstname Local \
    --lastname Admin \
    --role Admin \
    --email admin@example.com
```

## Start Airflow

```bash
docker compose -f docker-compose.yml \
    -f docker-compose.airflow.yml \
    up -d --no-build airflow-webserver airflow-scheduler
```

Open http://127.0.0.1:8080.

Unpause warehouse_etl to enable hourly execution,
or trigger a run manually through the dashboard.

## Stop Airflow

```bash
docker compose -f docker-compose.yml \
    -f docker-compose.airflow.yml \
    stop airflow-webserver airflow-scheduler
```

PostgreSQL remains running.

## Security

This configuration is intended for local development only.
Production deployments require managed secrets, stronger
authentication, secure networking and appropriate monitoring.

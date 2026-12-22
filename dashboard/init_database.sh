#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "===== INITIALIZE METABASE SECRETS ====="

bash dashboard/init_secrets.sh

MB_DB_PASS=$(sed -n 's/^MB_DB_PASS=//p' .env.metabase)
METABASE_READER_PASSWORD=$(sed -n 's/^METABASE_READER_PASSWORD=//p' .env.metabase)

export MB_DB_PASS METABASE_READER_PASSWORD

echo "===== VERIFY POSTGRESQL AVAILABILITY ====="

docker exec break-pipeline-db \
    pg_isready -U dev -d warehouse

echo "===== VERIFY REQUIRED WAREHOUSE TABLES ====="

docker exec -i break-pipeline-db \
    psql -X -v ON_ERROR_STOP=1 -U dev -d warehouse <<'SQL'

DO $$
DECLARE
    relation_name text;
BEGIN
    FOREACH relation_name IN ARRAY ARRAY[
        'mart.fact_sales',
        'mart.dim_product',
        'mart.dim_date',
        'mart.dim_status',
        'analytics.fct_sales',
        'analytics.daily_sales',
        'ops.pipeline_runs',
        'ops.watermarks',
        'ops.fault_runs',
        'ops.quality_runs',
        'ops.quality_results',
        'ops.quality_alerts'
    ]
    LOOP
        IF to_regclass(relation_name) IS NULL THEN
            RAISE EXCEPTION
                'Required relation missing: %', relation_name;
        END IF;
    END LOOP;
END;
$$;

SQL

echo "===== PROVISION METABASE DATABASE ROLES ====="

docker exec -i \
    -e MB_DB_PASS \
    -e METABASE_READER_PASSWORD \
    break-pipeline-db \
    psql -X -v ON_ERROR_STOP=1 -U dev -d postgres <<'SQL'

\getenv app_password MB_DB_PASS
\getenv reader_password METABASE_READER_PASSWORD

SELECT format(
    'CREATE ROLE metabase_app LOGIN PASSWORD %L',
    :'app_password'
)
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'metabase_app'
)
\gexec

SELECT format(
    'CREATE ROLE metabase_reader LOGIN PASSWORD %L',
    :'reader_password'
)
WHERE NOT EXISTS (
    SELECT 1 FROM pg_roles
    WHERE rolname = 'metabase_reader'
)
\gexec

ALTER ROLE metabase_app
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS;

ALTER ROLE metabase_reader
    LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE
    NOREPLICATION NOBYPASSRLS;

ALTER ROLE metabase_reader
    SET default_transaction_read_only = on;

SELECT
    'CREATE DATABASE metabase_meta OWNER metabase_app'
WHERE NOT EXISTS (
    SELECT 1 FROM pg_database
    WHERE datname = 'metabase_meta'
)
\gexec

DO $$
BEGIN
    IF NOT EXISTS (
        SELECT 1
        FROM pg_database d
        JOIN pg_roles r ON r.oid = d.datdba
        WHERE d.datname = 'metabase_meta'
          AND r.rolname = 'metabase_app'
    ) THEN
        RAISE EXCEPTION
            'Unexpected Metabase database owner';
    END IF;
END;
$$;

REVOKE CONNECT ON DATABASE metabase_meta FROM PUBLIC;

GRANT CONNECT ON DATABASE metabase_meta TO metabase_app;
GRANT CONNECT ON DATABASE warehouse TO metabase_reader;

SQL

echo "===== CONFIGURE WAREHOUSE PERMISSIONS ====="

docker exec -i break-pipeline-db \
    psql -X -v ON_ERROR_STOP=1 -U dev -d warehouse <<'SQL'

BEGIN;

GRANT USAGE ON SCHEMA mart, analytics, ops
TO metabase_reader;

GRANT SELECT ON TABLE
    mart.fact_sales,
    mart.dim_product,
    mart.dim_date,
    mart.dim_status,
    analytics.fct_sales,
    analytics.daily_sales,
    ops.pipeline_runs,
    ops.watermarks,
    ops.fault_runs,
    ops.quality_runs,
    ops.quality_results,
    ops.quality_alerts
TO metabase_reader;

COMMIT;

SQL

echo "===== VERIFY APPLICATION ACCOUNT LOGIN ====="

PGPASSWORD="$MB_DB_PASS" docker exec \
    -e PGPASSWORD \
    break-pipeline-db \
    psql -X -q -v ON_ERROR_STOP=1 \
    -h 127.0.0.1 \
    -U metabase_app \
    -d metabase_meta \
    -c "SELECT current_user, current_database();"

echo "===== VERIFY WAREHOUSE READER LOGIN ====="

PGPASSWORD="$METABASE_READER_PASSWORD" docker exec \
    -e PGPASSWORD \
    break-pipeline-db \
    psql -X -q -v ON_ERROR_STOP=1 \
    -h 127.0.0.1 \
    -U metabase_reader \
    -d warehouse \
    -c "SELECT current_user, current_database();" \
    -c "SHOW default_transaction_read_only;" \
    -c "SELECT COUNT(*) FROM analytics.fct_sales;" \
    -c "SELECT COUNT(*) FROM analytics.daily_sales;"

unset MB_DB_PASS METABASE_READER_PASSWORD

echo "METABASE DATABASE PROVISIONING COMPLETED"

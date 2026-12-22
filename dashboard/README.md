# Analytics and Pipeline Observability

The analytics layer uses Metabase to visualize business
performance, pipeline execution, data quality and controlled
fault-injection experiments.

## Dashboard Inventory

| Dashboard | Cards |
|---|---:|
| Business Analytics Overview | 11 |
| Pipeline Observability | 11 |
| Data Quality Monitoring | 12 |
| Fault Injection & Recovery | 12 |
| Total | 46 |

## Prerequisites

- Docker and Docker Compose
- Python 3.10 or newer
- Bash, OpenSSL and curl
- Initialized PostgreSQL warehouse
- Completed warehouse transformations
- Built dbt analytical models
- Initialized operational and quality-monitoring tables

## Start Metabase

From the repository root:

```bash
bash dashboard/start_metabase.sh
```

The startup utility initializes local credentials, starts
PostgreSQL, provisions database roles and permissions,
starts Metabase and verifies its health endpoint.

Open http://localhost:3000.

## Initial Metabase Configuration

For a new installation, complete the Metabase setup wizard
and create a local administrator account.

Configure the warehouse database connection:

| Setting | Value |
|---|---|
| Database type | PostgreSQL |
| Display name | warehouse |
| Host | db |
| Port | 5432 |
| Database | warehouse |
| Username | metabase_reader |
| Password | METABASE_READER_PASSWORD from .env.metabase |

Do not use the privileged development account for dashboard
queries.

## Directory Structure

```text
dashboard/
├── README.md
├── init_secrets.sh
├── init_database.sh
├── start_metabase.sh
├── export_dashboards.py
├── validate_exports.py
├── manifest.json
├── definitions/
└── queries/
```

## Dashboard Definitions

The definitions directory contains four JSON documents
describing dashboard layouts, saved questions, visualization
settings and native SQL queries.

The queries directory contains 46 individual SQL files.

The manifest records the expected dashboard inventory.

The JSON files use a project-specific export format.
They are not directly importable through Metabase's
standard interface.

## Reconstructing Dashboards

1. Complete the initial Metabase configuration.
2. Create the four dashboards listed in the manifest.
3. Open the corresponding JSON definition.
4. Create a native SQL question for each card using its
   referenced SQL file.
5. Select the visualization specified by the display field.
6. Apply the relevant visualization settings.
7. Save the question using the recorded name.
8. Add the question to its dashboard.
9. Arrange cards using the recorded layout dimensions.
10. Verify all queries execute successfully.

Source dashboard IDs and question IDs are reference values
from the original installation. New installations assign
their own identifiers.

## Export Existing Dashboards

```bash
python3 dashboard/export_dashboards.py
python3 dashboard/validate_exports.py
```

The exporter reads Metabase application metadata and
includes only the four project dashboards.

It excludes the sample dashboard, unattached duplicate
questions and application user records.

Repeated exports of unchanged metadata were verified
to produce identical file checksums.

## Security

Metabase uses separate database accounts:

- metabase_app: application metadata database owner.
- metabase_reader: restricted analytical warehouse reader.

Local secrets are generated in .env.metabase with
restricted file permissions.

Credentials and metadata database backups must never
be committed to Git.

## Backup

Create a private metadata backup from the repository root:

```bash
umask 077
mkdir -p backups

docker exec break-pipeline-db \
    pg_dump -U dev -d metabase_meta -Fc \
    > "backups/metabase_meta_$(date +%Y%m%d_%H%M%S).dump"
```

Retain the corresponding encryption secret securely.
The metadata archive alone may not be sufficient to recover
encrypted connection credentials.

Archive readability has been verified. Full restoration
has not yet been tested.

## Stop Metabase

```bash
docker compose --env-file .env.metabase \
    -f docker-compose.yml \
    -f docker-compose.metabase.yml \
    stop metabase
```

Stopping Metabase does not delete its application database.

## Validation Results

- Four dashboard definitions exported.
- Forty-six dashboard cards exported.
- Forty-six native SQL queries executed successfully
  using the restricted reader account.
- Deterministic export checks passed.
- Structural export validation passed.
- Initial sensitive-pattern scan reported zero findings.
- Repeated database provisioning preserved existing
  credential contents and dashboard metadata counts.
- Unified startup and health verification passed.

## Known Limitations

- Dashboard reconstruction is currently manual.
- Fresh-install reconstruction has not been tested.
- Export metadata depends on the Metabase internal schema.
- The exporter supports the current four-dashboard inventory.
- Sensitive-pattern scanning is not a complete security audit.
- Full backup restoration remains unverified.
- SQL execution tests do not establish visual rendering
  correctness or complete business metric accuracy.

#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "===== METABASE STARTUP ====="

command -v docker >/dev/null
command -v python3 >/dev/null
command -v curl >/dev/null

docker info >/dev/null

echo "===== INITIALIZE SECRETS ====="

bash dashboard/init_secrets.sh

COMPOSE=(
    docker compose
    --env-file .env.metabase
    -f docker-compose.yml
    -f docker-compose.metabase.yml
)

echo "===== VALIDATE COMPOSE CONFIGURATION ====="

"${COMPOSE[@]}" config --quiet

echo "===== START POSTGRESQL ====="

"${COMPOSE[@]}" up -d db

echo "===== WAIT FOR POSTGRESQL ====="

DB_READY=0

for attempt in $(seq 1 30); do
    if docker exec break-pipeline-db \
        pg_isready -U dev -d warehouse >/dev/null 2>&1
    then
        DB_READY=1
        echo "PostgreSQL is ready."
        break
    fi

    sleep 2
done

if [[ "$DB_READY" -ne 1 ]]; then
    echo "ERROR: PostgreSQL did not become ready."
    exit 1
fi

echo "===== PROVISION METABASE DATABASE ====="

bash dashboard/init_database.sh

echo "===== START METABASE CONTAINER ====="

"${COMPOSE[@]}" up -d --no-deps metabase

echo "===== WAIT FOR METABASE HEALTH ====="

METABASE_READY=0

for attempt in $(seq 1 60); do
    if RESPONSE=$(curl \
        --fail \
        --silent \
        --max-time 5 \
        http://localhost:3000/api/health 2>/dev/null)
    then
        if printf '%s' "$RESPONSE" | python3 -c '
import json
import sys

data = json.load(sys.stdin)
sys.exit(0 if data.get("status") == "ok" else 1)
'
        then
            METABASE_READY=1
            echo "Metabase is healthy."
            break
        fi
    fi

    echo "Waiting for Metabase ($attempt/60)..."
    sleep 5
done

if [[ "$METABASE_READY" -ne 1 ]]; then
    echo "ERROR: Metabase health check timed out."
    exit 1
fi

echo "===== CONTAINER STATUS ====="

"${COMPOSE[@]}" ps db metabase

echo "===== METABASE STARTUP COMPLETED ====="

echo "Metabase URL: http://localhost:3000"

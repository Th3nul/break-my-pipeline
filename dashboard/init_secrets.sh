#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="$ROOT/.env.metabase"

umask 077

if [[ -e "$ENV_FILE" ]]; then
    if [[ ! -f "$ENV_FILE" || -L "$ENV_FILE" ]]; then
        echo "ERROR: Unexpected environment file type"
        exit 1
    fi

    chmod 600 "$ENV_FILE"

    echo "Existing Metabase credentials preserved."
else
    command -v openssl >/dev/null

    (
        set -o noclobber

        {
            printf 'MB_DB_PASS=%s\n' \
                "$(openssl rand -hex 24)"

            printf 'METABASE_READER_PASSWORD=%s\n' \
                "$(openssl rand -hex 24)"

            printf 'MB_ENCRYPTION_SECRET_KEY=%s\n' \
                "$(openssl rand -hex 32)"

            printf 'MB_SESSION_SECRET_KEY=%s\n' \
                "$(openssl rand -hex 32)"
        } > "$ENV_FILE"
    )

    chmod 600 "$ENV_FILE"

    echo "New Metabase credentials generated."
fi

python3 - "$ENV_FILE" <<'PY'
import re
import sys
from pathlib import Path

path = Path(sys.argv[1])

required = {
    "MB_DB_PASS": 48,
    "METABASE_READER_PASSWORD": 48,
    "MB_ENCRYPTION_SECRET_KEY": 64,
    "MB_SESSION_SECRET_KEY": 64,
}

values = {}

for line in path.read_text().splitlines():
    line = line.strip()

    if not line or line.startswith("#"):
        continue

    key, separator, value = line.partition("=")

    if not separator:
        raise SystemExit("Invalid environment file format")

    if key in values:
        raise SystemExit(f"Duplicate variable: {key}")

    values[key] = value

for key, length in required.items():
    value = values.get(key, "")

    if not re.fullmatch(
        rf"[0-9a-fA-F]{{{length}}}", value
    ):
        raise SystemExit(f"Missing or invalid variable: {key}")

    print(f"PASS: {key} configured")

print("PASS: All required secrets validated")
PY

echo "METABASE SECRET INITIALIZATION COMPLETED"

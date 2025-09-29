#!/bin/bash
# Restore the PostgreSQL database from a SQL dump file.

set -euo pipefail

if [ $# -lt 1 ]; then
  echo "Usage: $0 <dump-file.sql>"
  exit 1
fi

INPUT="$1"

if [ -z "${DATABASE_URL:-}" ]; then
  echo "DATABASE_URL environment variable is not set"
  exit 1
fi

echo "Restoring database from $INPUT..."
psql "$DATABASE_URL" -f "$INPUT"
echo "Restore complete."